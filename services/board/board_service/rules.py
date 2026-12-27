"""Shadow decisions and their comparison with Git. Pure functions, no I/O.

Eligibility follows the Git board (issue_board.py and board_model.py). The service
adds one thing the Git board cannot check: what other machines have already done.
"""
import re

STATUSES = ("Inbox", "Backlog", "Ready", "In Progress", "Parked", "Blocked", "Done")
ACTIONS = ("reserve", "claim", "finish", "move", "file")
# Written: the command changed the board files and leaves the commit to its caller.
OUTCOMES = ("committed", "written", "refused", "failed")
DONE = ("committed", "written")
FINAL = ("agree", "conflict", "wrong-refusal", "wrong-grant", "unseen", "imported", "void")
OPEN = ("conflict", "wrong-refusal", "wrong-grant", "unseen")
HOLD_SECONDS = 15 * 60
MAX_NUMBER = 9999

CARD = re.compile(r"[A-Z]{2,8}-\d{4}")
AREA = re.compile(r"[A-Z]{2,8}")
KEY = re.compile(r"[a-f0-9]{32}")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
COMMIT = re.compile(r"[a-f0-9]{40}|[a-f0-9]{64}")
REASON = re.compile(r"[a-z][a-z0-9-]{0,63}")
TOKEN = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")

# Refusals that say another machine got there first. Git committing anyway is the
# conflict this service exists to catch. Any other refusal of work Git accepted is
# the service's own mistake until a person decides otherwise.
RIVAL_REASONS = {"already-claimed", "claim-pending", "held-elsewhere", "stale-view", "id-in-use"}


class Invalid(ValueError):
    """The request is malformed. Messages never echo request content."""


def text(value, pattern, field):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise Invalid("invalid " + field)
    return value


def one_of(value, allowed, field):
    if not isinstance(value, str) or value not in allowed:
        raise Invalid("invalid " + field)
    return value


def number(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise Invalid("invalid " + field)
    return value


def cards(value, field, limit=256):
    if not isinstance(value, list) or len(value) > limit:
        raise Invalid("invalid " + field)
    found = [text(v, CARD, field) for v in value]
    if len(set(found)) != len(found):
        raise Invalid("duplicate " + field)
    return found


def fields(value, required, optional=()):
    """Refuse unknown fields, so card titles and text cannot reach storage by accident."""
    if not isinstance(value, dict):
        raise Invalid("expected an object")
    if set(required) - value.keys():
        raise Invalid("missing field")
    if value.keys() - set(required) - set(optional):
        raise Invalid("unknown field")
    return value


ASK_FIELDS = {
    "reserve": ("area", "count"),
    "claim": ("id", "from", "deps"),
    "finish": ("id", "from", "to", "deps"),
    "move": ("id", "from", "to", "deps"),
    "file": ("id", "deps"),
}


def check_ask(ask):
    action = one_of(ask.get("action") if isinstance(ask, dict) else None, ACTIONS, "action")
    fields(ask, ("key", "action", "session", "worktree", "base", *ASK_FIELDS[action]),
           ("epoch", *(("rejected", "token") if action in ("finish", "move") else ())))
    text(ask["key"], KEY, "key")
    text(ask["session"], NAME, "session")
    text(ask["worktree"], NAME, "worktree")
    text(ask["base"], COMMIT, "base")
    if "epoch" in ask:
        text(ask["epoch"], KEY, "epoch")
    if action == "reserve":
        text(ask["area"], AREA, "area")
        number(ask["count"], 1, 64, "count")
        return ask
    if type(ask.get("rejected", False)) is not bool:
        raise Invalid("invalid rejected")
    text(ask["id"], CARD, "id")
    cards(ask["deps"], "deps")
    if "from" in ask:
        one_of(ask["from"], STATUSES, "from")
    if "to" in ask:
        one_of(ask["to"], STATUSES if action == "move" else ("Done", "Parked"), "to")
    if "token" in ask:
        if ask["to"] not in ("Parked", "Blocked"):
            raise Invalid("token belongs to a parked or blocked card")
        text(ask["token"], TOKEN, "token")
    return ask


def check_report(report, ask):
    fields(report, ("key", "outcome"), ("commit", "ids", "reason", "ask", "answered"))
    outcome = one_of(report["outcome"], OUTCOMES, "outcome")
    if outcome == "committed":
        text(report.get("commit"), COMMIT, "commit")
    elif "commit" in report:
        raise Invalid("commit without a committed outcome")
    if type(report.get("answered", True)) is not bool:
        raise Invalid("invalid answered")
    if "reason" in report:
        text(report["reason"], REASON, "reason")
    if (ask["action"] == "reserve" and outcome in DONE) != ("ids" in report):
        raise Invalid("ids belong to a completed reservation")
    if "ids" in report:
        ids = cards(report["ids"], "ids", 64)
        if len(ids) != ask["count"] or any(split(i)[0] != ask["area"] for i in ids):
            raise Invalid("ids do not match the ask")
    return report


def target(ask):
    return {"claim": "In Progress", "file": "Backlog"}.get(ask["action"]) or ask["to"]


def split(card):
    area, value = card.rsplit("-", 1)
    return area, int(value)


def decide(ask, machine, card, rivals, view):
    """Answer one ask. `card` is the stored row or None. `rivals` are other sessions'
    unreported grants. `view` supplies epoch, next_number(area), done(id), known_id(id) and
    the project's `deferring` statuses, which may hold unfinished dependencies."""
    action = ask["action"]

    def refuse(reason, blocker=None):
        return dict(decision="refused", reason=reason, blocker=blocker)

    if ask.get("epoch", view.epoch) != view.epoch:
        return refuse("old-epoch")

    if action == "reserve":
        start, count = view.next_number(ask["area"]), ask["count"]
        if start + count > MAX_NUMBER:
            return refuse("exhausted")
        return dict(decision="granted", ids=[f"{ask['area']}-{n:04}" for n in range(start, start + count)])
    held = next((r for r in rivals if r["ask"].get("id") == ask["id"]), None)
    if action == "file":
        if card or held:
            return refuse("id-in-use", held and held["seq"])
        return dict(decision="granted") if view.known_id(ask["id"]) else refuse("not-reserved")
    if card is None:
        return refuse("unknown-card")
    status, to = card["status"], target(ask)
    if to == "In Progress" and status == "In Progress" and ask["from"] != "In Progress":
        return refuse("already-claimed", card["seq"])
    if held:
        return refuse("claim-pending" if target(held["ask"]) == "In Progress" else "stale-view", held["seq"])
    if status != ask["from"]:
        return refuse("stale-view", card["seq"])
    if action == "claim" and status != "Ready":
        return refuse("not-ready")
    if status == "Done" and to != "Done":
        return refuse("terminal")
    if status == "In Progress" and card["machine"] not in (None, machine):
        return refuse("held-elsewhere", card["seq"])
    if to not in view.deferring and not all(view.done(d) for d in ask["deps"]):
        return refuse("dependencies")
    return dict(decision="granted")


def compare(ask, answer, report, *, taken=(), offered_taken=False, explained=False, rival=False,
            withdrawn=False):
    """Classify one reported operation. Returns (result, detail).

    taken          IDs in the report that Git had already given to other work
    offered_taken  the service itself offered an ID that other work already had
    explained      the ID gap comes from another session's reservation
    rival          the service granted other work on the same card, and Git took both
    withdrawn      the work that caused this refusal was never carried out
    """
    outcome = report["outcome"]
    granted = answer["decision"] == "granted"
    if report.get("answered") is False:
        return "late", "no-answer"  # The answer existed but came too late to be compared fairly.
    if outcome == "failed":
        return "void", report.get("reason", "not-carried-out")
    if outcome == "refused":
        return ("wrong-grant", "git-refused") if granted else ("agree", answer["reason"])
    if not granted:
        reason = answer["reason"]
        if reason == "old-epoch":
            return "void", "service-restored"
        if withdrawn:
            return "wrong-refusal", "blocker-withdrawn"
        return ("conflict" if reason in RIVAL_REASONS else "wrong-refusal"), reason
    if ask["action"] != "reserve":
        return ("wrong-grant", "duplicate-missed") if rival else ("agree", "same")
    if offered_taken:
        return "wrong-grant", "offered-used-id"
    if taken:
        return "conflict", "duplicate-id"
    if report["ids"] == answer["ids"]:
        return "agree", "same"
    if split(report["ids"][0])[1] > split(answer["ids"][0])[1]:
        return "unseen", "id-never-reported"  # Git used a number nobody told the service about.
    return ("agree", "known-reservation") if explained else ("wrong-refusal", "skipped-free-id")
