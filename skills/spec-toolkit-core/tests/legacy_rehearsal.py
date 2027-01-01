"""Single-prefix fixture adapter. No live migration command or remote access."""

import json
from pathlib import Path
import sqlite3
import sys
from contextlib import closing

from project_fixtures import git

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import allocation
import board_model as board
import issue_board
import shared_board
from shared_intake import digest, encode, locate, require


def inventory(root, config, reconciled):
    """Use a complete, quiescent, single-worktree project or decline the exercise."""
    require(
        git(root, "rev-parse", "--is-shallow-repository") == "false", "shallow history"
    )
    require(not git(root, "status", "--porcelain"), "pending edits")
    require(
        git(root, "worktree", "list", "--porcelain").count("worktree ") == 1,
        "other lanes",
    )
    head = git(root, "rev-parse", "HEAD")
    require(
        git(root, "branch", "--show-current") == "main"
        and not git(root, "rev-list", "--all", "--not", head),
        "unreconciled history",
    )
    cards = issue_board.require_valid(root, config)
    counters, errors, history = allocation.inspect_counters(root, config, cards)
    require(
        not errors and len(counters) == 1 and not history["truncated"],
        "counter history",
    )
    prefix, (floor, _) = next(iter(counters.items()))
    require(not list((root / config["rfc_root"]).glob("RFC-*.md")), "issues only")
    active = {k for k, v in cards.items() if v.fields["status"] == "In Progress"}
    require(
        set(reconciled) == active and all(reconciled.values()), "reconcile every claim"
    )
    receipts = {}
    used = set()
    for path in sorted((root / config["reservations_dir"]).rglob("*.json")):
        receipt = json.loads(path.read_bytes())
        for cid in receipt["ids"]:
            require(cid not in used, "duplicate reservation")
            used.add(cid)
        receipts[str(path.relative_to(root))] = digest(path.read_bytes())
    return dict(
        head=head,
        project=config["project"],
        prefix=prefix,
        next=max(floor, history["high_water"].get(prefix, 1)),
        claims=reconciled,
        receipts=receipts,
        burned=sorted(used - cards.keys()),
        cards={
            cid: dict(
                path=str(c.path.relative_to(root)),
                sha256=digest(c.path.read_bytes()),
                fields=c.fields,
            )
            for cid, c in cards.items()
        },
    )


def stage(snapshot, root, topic):
    """Prepare stable bodies and retain the former paths and all original fields."""
    items = {}
    for cid, old in snapshot["cards"].items():
        source = root / old["path"]
        raw = source.read_bytes()
        require(digest(raw) == old["sha256"], "changed source")
        target = topic / "issues" / (cid + ".md")
        target.parent.mkdir(exist_ok=True)
        with target.open("xb") as out:
            out.write(
                board.parse_matter(raw, source).updated(
                    {"status": None, "parked_on": None, "blocked_by": None}
                )
            )
    git(topic, "add", "--", "issues")
    git(topic, "commit", "-m", "Stage stable issue paths")
    commit = git(topic, "rev-parse", "HEAD")
    for cid, old in snapshot["cards"].items():
        fields = old["fields"]
        loc, _ = locate(topic, "refs/heads/topic", commit, "issues/" + cid + ".md")
        status = {
            "Ready": "ready",
            "In Progress": "ready",
            "Parked": "paused",
            "Done": "done",
            "Blocked": "blocked",
            "Backlog": "backlog",
        }[fields["status"]]
        items[cid] = dict(
            id=cid,
            locator=loc,
            version=1,
            generation=0,
            owner=None,
            status=status,
            depends_on=fields["depends_on"],
            edges=fields.get("metadata", {}).get("edges", []),
            external=fields.get("external_depends_on", []),
            legacy=old,
        )
    return items


def freeze(root, config, snapshot, directory, cfg, items):
    """Acquire the real Git board's exclusive lock. Keep it on a failed switch."""
    lock = root / ".git/implement-rfc-board.lock"
    with lock.open("x") as f:
        f.write("frozen")
    require(snapshot == inventory(root, config, snapshot["claims"]), "stale inventory")
    cfg.update(
        next=dict(issue=snapshot["next"], rfc=1),
        project=snapshot["project"],
        prefix=snapshot["prefix"],
        rehearsal=dict(
            lock=str(lock),
            directory=str(directory.resolve()),
            snapshot=digest(encode(items)),
        ),
    )
    with closing(sqlite3.connect(directory / "board.sqlite")) as db:
        shared_board.initialize(db, cfg, items)
    (directory / "config.json").write_bytes(encode(cfg))
    return lock


def snapshot_db(path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        require(
            db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "integrity"
        )
        state = json.loads(db.execute("SELECT data FROM realm").fetchone()[0])
        journal = [
            dict(actor=a, key=k, fingerprint=f, receipt=json.loads(r))
            for a, k, f, r in db.execute("SELECT * FROM operations ORDER BY rowid")
        ]
        return dict(state=state, journal=journal)


def verify_restore(path, expected):
    actual = snapshot_db(path)
    require(actual == expected, "incomplete state or journal")
    return actual


def backup(source, target):
    require(not target.exists(), "retain existing backup")
    with (
        closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db,
        closing(sqlite3.connect(target)) as copy,
    ):
        db.backup(copy)
    require(snapshot_db(source) == snapshot_db(target), "incomplete backup")


def project(snapshot, saved, topic, root, config):
    """Build a reviewable legacy diff and keep every receipt outside Git."""
    state = saved["state"]
    require(
        state["project"] == snapshot["project"]
        and state["prefix"] == snapshot["prefix"]
        and state["next"]["issue"] >= snapshot["next"]
        and state["next"]["rfc"] == 1,
        "wrong project or counter",
    )
    require(snapshot["cards"].keys() <= state["items"].keys(), "missing legacy rows")
    prefix, floor = state["prefix"], state["next"]["issue"]
    allocated = {f"{prefix}-{n:04d}" for n in range(snapshot["next"], floor)}
    require(
        set(state["items"]) == snapshot["cards"].keys() | allocated,
        "missing or unexpected allocation",
    )
    counter = root / config["next_id"]["path"]
    changes = {counter: f"{prefix}-{floor:04d}\n".encode()}
    disposition = {}
    for cid, row in state["items"].items():
        old = snapshot["cards"].get(cid)
        if old:
            require(old == row["legacy"], "mismatched original")
            changes[root / old["path"]] = None
        if row["status"] in ("reserved", "retired"):
            require(not old, "lost legacy body")
            disposition[cid] = "burned"
            continue
        loc = row["locator"]
        actual, raw = locate(topic, loc["ref"], loc["commit"], loc["path"])
        require(loc == actual, "changed locator")
        status = {
            "ready": "Ready",
            "paused": "Parked",
            "done": "Done",
            "backlog": "Backlog",
            "in-progress": "Blocked",
            "blocked": "Blocked",
        }[row["status"]]
        fields = old["fields"] if old else {}
        if row["edges"] or row["external"]:
            status = "Blocked"
        (lane,) = (k for k, v in config["lane_statuses"].items() if v == status)
        name = Path(old["path"]).name if old else cid + "-issue.md"
        dest = root / config["issue_root"] / lane / name
        matter = board.parse_matter(raw, dest)
        require(matter.values["id"] == cid, "wrong body")
        updates = dict(status=status)
        if status == "Parked":
            updates["parked_on"] = fields.get("parked_on", "human-review")
        if status == "Blocked":
            updates["blocked_by"] = fields.get("blocked_by", "reconcile-shared-state")
        changes[dest] = matter.updated(updates)
        disposition[cid] = str(dest.relative_to(root))
    # The on-disk counter is still frozen at the pre-switch value. Check the
    # proposed range above and validate the full board again before unlocking.
    projected, errors = board.read_cards(root, config, changes)
    require(
        not errors and not board.validate_cards(projected, config),
        "invalid reverse projection",
    )
    require(
        set(projected) == {cid for cid, v in disposition.items() if v != "burned"},
        "missing projection",
    )
    return changes, disposition
