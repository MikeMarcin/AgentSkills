"""Offline review companion. The producer remains the only decision writer."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from attended_review import Session, lock, canonical, open_session, require_text


def check(value, message):
    if not value:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return json.dumps(
        value, sort_keys=True, ensure_ascii=False, allow_nan=False
    ).encode()


def load(path):
    check(not path.is_symlink(), "linked record")
    return json.loads(path.read_bytes())


def store(path, data):
    """Complete bytes appear once, including after a lost acknowledgement."""
    check(not path.is_symlink(), "linked record")
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path)
        except FileExistsError:
            check(path.read_bytes() == data, "conflicting destination")
    if os.name == "posix":
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def route(directory, project, recipient):
    check(
        directory.is_dir() and not directory.is_symlink(), "private mailbox unavailable"
    )
    if os.name == "posix":
        check(
            directory.stat().st_uid == os.getuid()
            and directory.stat().st_mode & 0o077 == 0,
            "private directory required",
        )
    scope = load(directory / "route.json")
    check(
        scope["project"] == project and scope["recipient"] == recipient,
        "wrong audience",
    )
    for key in ("origin", "review", "project", "recipient", "session"):
        require_text(scope[key], key)
    return scope


def pin(card):
    meta = card["metadata"]
    check(
        card.get("document")
        and meta["material_sha256"] == digest(card["document"].encode()),
        "missing or changed material",
    )
    check(
        meta["state"] in ("committed", "working") and len(meta["base"]) in (40, 64),
        "bind a base and working state",
    )
    check(card["fingerprint"] == canonical(card), "candidate identity mismatch")
    return dict(
        id=card["id"],
        revision=card["revision"],
        fingerprint=card["fingerprint"],
        material=meta["material_sha256"],
        base=meta["base"],
        state=meta["state"],
    )


def notify(session, box, scope, selected):
    status = session.status(full=True)
    check(
        status["session"] == scope["session"] and status.get("mode") != "hosted",
        "wrong review origin",
    )
    cards = {c["id"]: c for c in status["candidates"]}
    records = []
    for cid in selected:
        c = cards[cid]
        check(c["phase"] == "ready" and c["protected"], "candidate not protected")
        require_text(c.get("why"), "impact")
        require_text(c.get("note"), "recommendation and alternative")
        identity = pin(c)
        key = digest(encoded([scope, cid, c["revision"]]))
        record = dict(
            schema="review.request.v1",
            scope=scope,
            candidate=identity,
            title=c["title"],
            impact=c["why"],
            options=c["note"],
            criteria=c["criteria"],
            document=c["document"],
        )
        out = session.directory / ("request-" + key + ".json")
        store(out, encoded(record))
        records.append(out)
    check(
        route(box, scope["project"], scope["recipient"]) == scope, "wrong destination"
    )
    for out in records:
        store(box / out.name, out.read_bytes())
        store(out.with_suffix(".sent"), digest(out.read_bytes()).encode())
    return [str(box / p.name) for p in records]


def archive(path, scope):
    data = load(path)
    Session.check_version(data)
    check(
        data["id"] == scope["session"] and data.get("handed_back"),
        "wrong session or no Hand Back",
    )
    check(
        data["events"][-1]["kind"] == "handed-back"
        and data["events"][-1]["sequence"] == data["sequence"],
        "invalid event boundary",
    )
    for candidate in data["candidates"].values():
        pin(candidate)
    return data


def freeze(session, scope):
    """Bind the existing producer export without rewriting any legacy field."""
    data = session.path.read_bytes()
    saved = Session(session.root, session.registry, session.directory).load()
    check(
        saved == json.loads(data) and saved["sequence"] == session.status()["sequence"],
        "stale export",
    )
    name = f"handback-{saved['sequence']:020d}"
    root = session.directory
    with lock(root / ".freeze"):
        path = root / (name + ".archive")
        store(path, data)
        archive(path, scope)
        earlier = sorted(p for p in root.glob("handback-*.json") if p.stem < name)
        check(
            not earlier or earlier[-1].with_suffix(".ack").exists(),
            "reconcile previous pending handback",
        )
        notice = dict(
            schema="review.handback.v1",
            scope=scope,
            archive_sha256=digest(data),
            sequence=saved["sequence"],
            previous=digest(earlier[-1].read_bytes()) if earlier else None,
            candidates=[pin(c) for c in saved["candidates"].values()],
        )
        out = root / (name + ".json")
        store(out, encoded(notice))
        return out


def verify(out, scope):
    record = load(out)
    check(
        record["schema"] == "review.handback.v1" and record["scope"] == scope,
        "wrong audience or format",
    )
    path = out.with_suffix(".archive")
    check(
        digest(path.read_bytes()) == record["archive_sha256"],
        "missing or damaged archive",
    )
    data = archive(path, scope)
    check(
        record["sequence"] == data["sequence"]
        and record["candidates"] == [pin(c) for c in data["candidates"].values()],
        "changed handback",
    )
    return data


def deliver(out, box, scope):
    verify(out, scope)
    check(
        route(box, scope["project"], scope["recipient"]) == scope, "wrong destination"
    )
    dest = box / out.name
    with lock(box / ".deliver"):
        prior = sorted(box.glob("handback-*.json"))
        if not dest.exists():
            previous = digest(prior[-1].read_bytes()) if prior else None
            check(
                (not prior or dest.name > prior[-1].name)
                and previous == load(out)["previous"],
                "reconcile destination history",
            )
        else:
            check(dest.read_bytes() == out.read_bytes(), "conflicting destination")
        store(dest.with_suffix(".archive"), out.with_suffix(".archive").read_bytes())
        store(dest, out.read_bytes())
        data = verify(dest, scope)
        receipt = dict(
            record=dest.name,
            sha256=digest(dest.read_bytes()),
            sequence=data["sequence"],
        )
        store(out.with_suffix(".ack"), encoded(receipt))
        return receipt


def search(box, project, recipient, query):
    scope = route(box, project, recipient)
    matches = []
    previous = None
    for path in sorted(box.glob("handback-*.json")):
        check(load(path)["previous"] == previous, "missing handback history")
        data = verify(path, scope)
        previous = digest(path.read_bytes())
        for cid, c in data["candidates"].items():
            verdict = (c.get("decision") or {}).get("outcome", "pending")
            if (
                query.casefold()
                in (
                    json.dumps(c, ensure_ascii=False) + data["handed_back"] + verdict
                ).casefold()
            ):
                matches.append(
                    dict(
                        record=path.name,
                        receipt=previous,
                        reviewed_at=data["handed_back"],
                        candidate=pin(c),
                        title=c["title"],
                        document=c["document"],
                        decision=c.get("decision"),
                        outcome=verdict,
                        superseded=c.get("superseded", []),
                        landing="unknown",
                    )
                )
    for match in matches:
        match["latest_snapshot"] = match["receipt"] == previous
    return matches


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["notify", "freeze", "deliver", "search"])
    for name in ("box", "state", "registry", "repo-root"):
        p.add_argument("--" + name, type=Path)
    for name in ("project", "recipient"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--candidate", action="append")
    p.add_argument("--query", default="")
    p.add_argument("--sequence", type=int)
    a = p.parse_args()
    if a.action == "search":
        result = search(a.box, a.project, a.recipient, a.query)
    else:
        scope = route(a.state, a.project, a.recipient)
        if a.action == "deliver":
            result = deliver(a.state / f"handback-{a.sequence:020d}.json", a.box, scope)
        else:
            check(a.registry and a.repo_root, "supply checkout and private registry")
            session = open_session(a.repo_root, a.registry, a.state)
            if a.action == "freeze":
                result = str(freeze(session, scope))
            else:
                check(a.candidate, "select prepared candidates")
                result = notify(session, a.box, scope, a.candidate)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps(dict(error=str(error))))
        raise SystemExit(1)
