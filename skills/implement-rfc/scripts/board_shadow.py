"""Compare each board command with the board service, without affecting the command.

Only projects named in this machine's private settings are compared. For every other
project watch() does nothing: no request, no file. For a named one it asks before the
command, reports after it, and starts a background process that saves to Git. Nothing
here prints during a board command, changes its result, or raises into it.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

import board_model as board
import project_config

HOME_ENV = "IMPLEMENT_RFC_HOME"
SESSIONS = ("CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID", "T3CODE_THREAD_ID")
STATUSES = dict(inbox="Inbox", backlog="Backlog", ready="Ready", in_progress="In Progress", parked="Parked",
                blocked="Blocked", done="Done")
RECONCILE_SECONDS = 3600
LOCK_SECONDS = 30 * 60


def settings_path():
    return Path(os.environ.get(HOME_ENV) or "~/.implement-rfc").expanduser() / "board" / "settings.json"


def token():
    """The token never leaves this machine except as the credential in its own requests."""
    path = settings_path().with_name("board.token")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as stream:
            stream.write(secrets.token_urlsafe(32) + "\n")
    except FileExistsError:
        pass
    return dict(token_file=str(path), token_sha256=hashlib.sha256(path.read_text().strip().encode()).hexdigest())


def enrolled(config):
    """This machine's settings for the project, or None. The only cost for other projects."""
    try:
        value = json.loads(settings_path().read_text(encoding="utf-8"))["projects"].get(config["project"])
        return value if isinstance(value, dict) else None
    except (OSError, ValueError, KeyError, AttributeError, TypeError):
        return None


def connect(root, config):
    from board_client import BoardClient
    session = next((os.environ[n] for n in SESSIONS if os.environ.get(n)), "cli")
    return BoardClient.load(settings_path(), config["project"], root, session)


def lane_status(config):
    return {config["lanes"][key]: status for key, status in STATUSES.items()}


def read_card(root, config, card):
    """Return (status, front matter) for a card that exists exactly once."""
    issues = Path(root) / config["issue_root"]
    found = [(status, path) for lane, status in lane_status(config).items() for path in (issues / lane).glob(card + "-*.md")]
    if len(found) != 1:
        return None, {}
    return found[0][0], board.parse_matter(found[0][1].read_bytes(), found[0][1]).values


class Seen:
    """What the command did, filled in by the command."""

    outcome, facts = "failed", dict(reason="no-change")

    def done(self, outcome, **facts):
        self.outcome, self.facts = outcome, facts


@contextmanager
def watch(root, config, action, card=None, *, skip=False, **facts):
    """Wrap one board command. `skip` is for dry runs and personal trackers."""
    seen, turn = Seen(), None
    if not skip and enrolled(config) is not None:
        try:
            turn = begin(root, config, action, card, facts)
        except Exception:
            pass
    try:
        yield seen
    except Exception as error:
        if turn:
            quietly(finish, root, config, turn, *explain(root, config, turn, error))
        raise
    if turn:
        quietly(finish, root, config, turn, seen.outcome, seen.facts)


def quietly(work, *args):
    try:
        work(*args)
    except Exception:
        pass


def begin(root, config, action, card, facts):
    from allocation import git
    fields = {}
    if action == "reserve":
        area = facts["area"]
        if area is None and config["next_id"]["mode"] == "single-file":
            area = (Path(root) / config["next_id"]["path"]).read_text(encoding="utf-8").strip().rsplit("-", 1)[0]
        fields = dict(area=area, count=facts["count"])
    elif action == "file":
        fields = dict(id=card, deps=[])
    else:
        status, matter = read_card(root, config, card)
        if status is None:
            return None  # The command is about to refuse an unknown card.
        fields = {"id": card, "deps": matter["depends_on"], "from": status}
        if action == "finish":
            decision = json.loads(Path(facts["acceptance"]).read_text(encoding="utf-8"))["decision"]
            fields["to"] = {"done": "Done", "human-pending": "Parked"}[decision]
            token = "human-review"
        elif action == "move":
            fields["to"] = lane_status(config)[facts["lane"]]
            token = facts["token"] or matter.get("parked_on") or matter.get("blocked_by")
        if fields.get("to") in ("Parked", "Blocked") and token:
            fields["token"] = token
        if fields.get("to") == "Done" and board.is_rejected(matter):
            fields["rejected"] = True
    client = connect(root, config)
    handle = client.ask(action, git(root, "rev-parse", "HEAD").stdout.strip(), **fields)
    return handle and (client, handle)


def explain(root, config, turn, error):
    """Did the board rules refuse, or did something local go wrong?"""
    ask = turn[1]["ask"]
    if isinstance(error, subprocess.CalledProcessError) and "id" in ask:
        target = "In Progress" if ask["action"] == "claim" else ask.get("to")
        try:
            if read_card(root, config, ask["id"])[0] == target != ask["from"]:
                return "written", {}  # The files moved and only the commit failed. The caller commits them.
        except (OSError, board.BoardError):
            pass
    found = error.diagnostics if isinstance(error, board.ValidationError) else \
        [error.diagnostic] if isinstance(error, board.BoardError) else []
    for diagnostic in found:
        if diagnostic.field == "claim":
            return "refused", dict(reason="not-ready")
        if diagnostic.field == "depends_on" and f"/{ask.get('id')}-" in diagnostic.path.replace("\\", "/"):
            return "refused", dict(reason="dependencies")
        if diagnostic.field == "lane" and "terminal" in diagnostic.reason:
            return "refused", dict(reason="terminal")
        if diagnostic.field == "counter":
            return "refused", dict(reason="exhausted")
    return "failed", dict(reason=re.sub(r"[^a-z0-9]+", "-", found[0].field.lower()).strip("-")[:60] if found else "command-error")


def finish(root, config, turn, outcome, facts):
    client, handle = turn
    client.report(handle, outcome, **facts)
    if enrolled(config).get("save", True):
        start_sync(root)


def start_sync(root):
    """Save to Git after the command, in a process that outlives it and holds none of its pipes."""
    options = dict(creationflags=0x00000008 | 0x00000200 | 0x08000000) if os.name == "nt" else dict(start_new_session=True)
    subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()), "--repo-root", str(root), "sync"], cwd=root,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **options)


# What the main branch did.

def tool_for(root, config, client):
    from board_git import Board, Repo
    return Board(Repo(root), config, client)


def main_board(tool, commit):
    """The whole board on main, in the form the service reads."""
    lanes, items = lane_status(tool.config), []
    for card, (path, _, matter) in sorted(tool.cards(commit).items()):
        status, values = lanes[path.split("/")[-2]], matter.values
        item = dict(id=card, status=status)
        token = values.get("parked_on") if status == "Parked" else values.get("blocked_by") if status == "Blocked" else None
        if isinstance(token, str) and board.TOKEN_RE.fullmatch(token):
            item["token"] = token
        if board.is_rejected(values):
            item["rejected"] = True
        items.append(item)
    counter, high = tool.config["next_id"]["path"], {}
    files = {p: b for p, b in tool.repo.files(commit, counter).items() if not p.rsplit("/", 1)[1].startswith("_")}
    for raw in tool.repo.read(files.values()):
        found = re.fullmatch(r"([A-Z]{2,8})-(\d{4})", raw.decode("utf-8", "replace").strip())
        if found:
            high[found[1]] = int(found[2])
    for item in items:
        area, number = item["id"].rsplit("-", 1)
        high[area] = max(high.get(area, 1), int(number) + 1)
    return dict(next=high, items=items)


def main_changes(tool, old, new):
    """Every card move and reservation committed on main between two commits, oldest first."""
    config, lanes = tool.config, lane_status(tool.config)
    raw = tool.repo.git("log", "--reverse", "--topo-order", "-c", "--raw", "--no-abbrev", "--no-renames", "-z",
                        "--format=%x01%H %ct", f"{old}..{new}", "--", config["issue_root"], config["reservations_dir"],
                        timeout=300).decode("utf-8", "surrogateescape")
    changes = []
    for block in raw.split("\x01")[1:]:
        parts = [p.strip("\n") for p in block.split("\0")]
        commit, at = parts[0].split()
        added, removed = {}, {}
        rows = iter(parts[1:])
        for meta in rows:
            if not meta.startswith(":"):
                continue
            path, kinds = next(rows), set(meta.split()[-1])
            if kinds not in ({"A"}, {"D"}):
                continue
            side, name = added if kinds == {"A"} else removed, path.rsplit("/", 1)[-1]
            receipt = re.match(r"([A-Z]{2,8})-(\d{4})--\1-(\d{4})--.*\.json$", name)
            if path.startswith(config["reservations_dir"] + "/") and receipt:
                if side is added:
                    changes.append(dict(commit=commit, at=int(at), ids=[
                        f"{receipt[1]}-{n:04}" for n in range(int(receipt[2]), int(receipt[3]) + 1)]))
                continue
            card = re.match(r"([A-Z]{2,8}-\d{4})-.*\.md$", name)
            lane = path.removeprefix(config["issue_root"] + "/").split("/")
            if card and len(lane) == 2 and lane[0] in lanes:
                side[card[1]] = lanes[lane[0]]
        for card in sorted(added.keys() | removed.keys()):
            if added.get(card) != removed.get(card):
                changes.append({"commit": commit, "at": int(at), "id": card, "from": removed.get(card), "to": added.get(card)})
    return changes


def reconcile(tool):
    """Tell the service what main shows, so that anything it was never told about is found."""
    import board_client
    from board_git import Problem
    import urllib.error
    for _ in range(5):
        new = tool.repo.heads()[tool.main]
        old = tool.client.send("open", timeout=30)["reconciled"]
        tool.repo.fetch(new)
        if old == new:
            return dict(commit=new, matched=0, findings=[])
        if not tool.repo.has(old) or old not in tool.repo.ancestors(new):
            raise Problem("main no longer contains the commit that was reconciled last")
        body = dict(main_board(tool, new), previous=old, commit=new, changes=main_changes(tool, old, new))
        try:
            reply = tool.client.send("reconcile", body, timeout=60)
        except urllib.error.HTTPError as error:
            error.close()
            if error.code != 409:
                raise
            continue  # Another machine did it first. Look again.
        if reply["entries"]:
            board_client.save(tool.client.state / "receipts" / f"reconcile-{new}.json", dict(receipt=reply))
        return {k: reply[k] for k in ("commit", "matched", "findings")}
    raise Problem("other machines kept reconciling; the next action will try again")


# The background process.

@contextmanager
def only_one(state):
    """Yield True for one process per project. Others leave a note, which that one reads."""
    from board_client import insist
    lock = state / "sync.lock"
    state.mkdir(mode=0o700, parents=True, exist_ok=True)
    try:
        if time.time() - lock.stat().st_mtime > LOCK_SECONDS:
            insist(lambda: lock.unlink(missing_ok=True))  # Its owner died.
    except OSError:
        pass
    try:
        os.close(insist(lambda: os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)))
    except FileExistsError:
        yield False
        return
    try:
        yield True
    finally:
        insist(lambda: lock.unlink(missing_ok=True))


def sync(root, config):
    """Deliver, save, check a checkpoint and, once an hour, reconcile."""
    from board_client import insist
    client, chosen = connect(root, config), enrolled(config)
    want = client.state / "sync.want"
    client.state.mkdir(mode=0o700, parents=True, exist_ok=True)
    insist(want.touch)
    result = None
    while want.exists():
        with only_one(client.state) as mine:
            if not mine:
                return dict(result="another process is syncing")
            while want.exists():
                insist(lambda: want.unlink(missing_ok=True))
                result = sync_once(root, config, client, chosen)
    return result


def sync_once(root, config, client, chosen):
    import board_client
    tool, last = tool_for(root, config, client), read_json(client.state / "sync.json")
    result = dict(at=time.time(), problems=[], reconciled_at=last.get("reconciled_at", 0))

    def step(name, work):
        try:
            result[name] = work()
        except Exception as error:  # Each step stands alone. The report shows what failed.
            result["problems"].append(dict(step=name, error=str(error)[:300], details=getattr(error, "details", [])[:20]))

    step("waiting", client.flush)
    step("save", tool.save)
    if result.get("save", {}).get("commit"):
        step("checkpoint", lambda: tool.checkpoint(result["save"]["commit"], push=chosen.get("checkpoints") == "push"))
    if time.time() - result["reconciled_at"] >= RECONCILE_SECONDS:
        step("reconcile", lambda: reconcile(tool))
        if "reconcile" in result:
            result["reconciled_at"] = time.time()
    board_client.save(client.state / "sync.json", result)
    return result


def read_json(path):
    from board_client import read
    try:
        return read(path)
    except (OSError, ValueError):
        return {}


# For people.

def report(project):
    client = connect(Path.cwd(), dict(project=project))
    totals, found = client.send("totals"), client.send("open", timeout=30)
    count = totals["operations"]
    return dict(
        project=project, operations=count, machines=totals["machines"], since=totals["since"],
        answered_percent=round(100 * (count - totals["unanswered"]) / count, 2) if count else None,
        totals=totals["totals"], unsaved=totals["unsaved"], reconciled=found["reconciled"],
        open=found["open"], open_count=found["count"], ahead=found["ahead"], ahead_count=found["ahead_count"],
        waiting_here=len(list((client.state / "pending").glob("*.json"))),
        refused_here=len(list((client.state / "refused").glob("*.json"))), last_sync=read_json(client.state / "sync.json"),
        checkpoint=read_json(client.state / "checkpoint.json"))


def show(value):
    if "error" in value:
        return f"{value['project']}: {value['error']}"

    def when(ms):
        return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
    lines = [f"{value['project']}: {value['operations']} operations from {value['machines']} machines"
             + (f" since {when(value['since'])} UTC, {value['answered_percent']}% answered in time" if value["operations"] else "")]
    lines.append("  " + (", ".join(f"{n} {k}" for k, n in sorted(value["totals"].items())) or "nothing recorded"))
    if value["unsaved"]["warning"]:
        lines.append(f"  WARNING: operations have waited {value['unsaved']['seconds'] // 60} minutes to reach Git")
    for key, text in (("waiting_here", "reports on this machine not delivered"), ("refused_here", "reports the service will never accept")):
        if value[key]:
            lines.append(f"  {value[key]} {text}")
    for problem in value["last_sync"].get("problems", []):
        lines.append(f"  last sync, {problem['step']}: {problem['error']} {'; '.join(problem['details'])}".rstrip())
    lines.append(f"  open: {value['open_count']}")
    for item in value["open"]:
        number = str(item["seq"]) + (f".{item['n']}" if "n" in item else "")
        lines.append(f"    {number}  {item['card']}  {item['result']}  {item['detail'] or ''}  {item.get('machine', '')}  {(item.get('commit') or '')[:12]}".rstrip())
    if value["ahead_count"]:
        lines.append(f"  reported but not on main yet: {value['ahead_count']}")
        lines += [f"    {a['seq']}  {a['card']}  {a['status']}  {a['machine']}  {when(a['at'])}" for a in value["ahead"]]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo-root", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help="deliver saved reports and save to Git now")
    commands.add_parser("reconcile", help="compare the service with main now")
    commands.add_parser("token", help="make this machine's token once, and print the hash its owner registers on the service")
    commands.add_parser("enroll", help="upload main's board as the starting point, once per project")
    summary = commands.add_parser("report", help="show totals and open items for this machine's projects")
    summary.add_argument("--project")
    summary.add_argument("--json", action="store_true")
    settle = commands.add_parser("settle", help="record your decision on one open item")
    settle.add_argument("number", help="the item's number in the report, such as 41 or 41.0")
    settle.add_argument("result", choices=("agree", "conflict", "wrong-refusal", "wrong-grant", "unseen", "imported", "void"))
    settle.add_argument("--reason", required=True, help="a few words joined by hyphens")
    args = parser.parse_args()
    try:
        if args.command == "report":
            projects = [args.project] if args.project else sorted(json.loads(settings_path().read_text(encoding="utf-8"))["projects"])
            values = []
            for project in projects:
                try:
                    values.append(report(project))
                except (OSError, ValueError) as error:
                    values.append(dict(project=project, error=str(error)))
            print(json.dumps(values) if args.json else "\n".join(map(show, values)))
            return int(any("error" in v for v in values))
        if args.command == "token":
            print(json.dumps(token()))
            return 0
        context = project_config.resolve_context(repo_root=args.repo_root)
        if context.mode != "project" or enrolled(context.config) is None:
            raise ValueError("this project is not enrolled on this machine")
        root, config = context.workflow_root, context.config
        client = connect(root, config)
        if args.command == "sync":
            result = sync(root, config)
        elif args.command == "reconcile":
            result = reconcile(tool_for(root, config, client))
        elif args.command == "enroll":
            tool = tool_for(root, config, client)
            commit = tool.repo.heads()[tool.main]
            tool.repo.fetch(commit)
            deferring = [lane_status(config)[lane] for lane in board.policy(config)["deferring_lanes"]]
            result = client.seed(dict(main_board(tool, commit), commit=commit, deferring=deferring))
            result.pop("entries")
        else:
            seq, _, n = args.number.partition(".")
            reply = client.send("settle", dict(seq=int(seq), result=args.result, reason=args.reason, **(dict(n=int(n)) if n else {})))
            from board_client import save
            save(client.state / "receipts" / f"settle-{reply['entries'][0]['entry']['seq']}.json", dict(receipt=reply))
            result = dict(settled=args.number, result=args.result)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
        result = dict(error=str(error), details=getattr(error, "details", []))
    print(json.dumps(result))
    return int("error" in result or bool(result.get("problems")))


if __name__ == "__main__":
    raise SystemExit(main())
