"""Offline review companion. The producer remains the only decision writer."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from attended_review import canonical, open_session, require_text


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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["notify"])
    for name in ("box", "state", "registry", "repo-root"):
        p.add_argument("--" + name, type=Path, required=True)
    for name in ("project", "recipient"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--candidate", action="append", required=True)
    a = p.parse_args()
    scope = route(a.state, a.project, a.recipient)
    session = open_session(a.repo_root, a.registry, a.state)
    result = notify(session, a.box, scope, a.candidate)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps(dict(error=str(error))))
        raise SystemExit(1)
