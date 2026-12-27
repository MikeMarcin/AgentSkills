"""Explicit, single-host coordination via private Unix sockets. No implicit enrollment."""

import argparse
import json
import os
from pathlib import Path
import re
import selectors
import socket
import sqlite3
import subprocess
import tempfile
import time
import uuid
from contextlib import ExitStack

import board_model
import shared_claims
from shared_intake import (
    digest,
    encode,
    require,
    read_source,
    render,
    locate,
    publication,
)

LIMIT = 2**20


def persist(path, value):
    """Never replace a journal entry after a timeout or concurrent writer."""
    raw = encode(value)
    require(not path.is_symlink(), "linked journal")
    with tempfile.NamedTemporaryFile(dir=path.parent) as out:
        out.write(raw)
        out.flush()
        os.fsync(out.fileno())
        try:
            os.link(out.name, path)
        except FileExistsError:
            require(path.read_bytes() == raw, "conflicting local operation key")
    directory = os.open(path.parent, os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


def reserve(state, source, actor):
    name = source["namespace"]
    old = state["sources"].get(name)
    if old:
        require(
            old["source"] == source, "bound source conflict: " + old["source"]["digest"]
        )
        return old
    refs = source["references"]
    require(
        refs and all(set(v) <= refs.keys() for v in refs.values()),
        "unresolved references",
    )
    mapping = {}
    for key in sorted(refs):
        kind = "rfc" if board_model.RFC_RE.fullmatch(key) else "issue"
        require(kind == "rfc" or board_model.ID_RE.fullmatch(key), "bad typed ID")
        n = state["next"][kind]
        require(0 < n <= 9999, "ID space exhausted")
        cid = ("RFC-" if kind == "rfc" else "") + state["prefix"] + f"-{n:04}"
        require(cid not in state["items"], "ID collision")
        mapping[key] = cid
        state["next"][kind] += 1
        state["items"][cid] = dict(
            id=cid, version=1, status="reserved", generation=0, owner=None
        )
    entry = dict(map=mapping, source=source, reserved_by=actor)
    state["sources"][name] = entry
    return entry


def apply(state, actor, role, request):
    action = request["action"]
    if action == "reserve":
        return reserve(state, request["source"], actor)
    require(role == "coordinator", "coordinator required")
    entry = state["sources"][request["namespace"]]
    require(
        not entry.get("published") and not entry.get("retired"),
        "reservation already resolved",
    )
    if action == "retire":
        require(request["reason"].strip(), "retirement reason required")
        entry["retired"] = request["reason"]
        for item in entry["map"].values():
            state["items"][item].update(status="retired", version=2)
    else:
        require(
            action == "publish"
            and set(request["documents"]) == set(entry["map"].values()),
            "incomplete publication",
        )
        for cid, doc in request["documents"].items():
            require(
                doc["locator"]["path"]
                == ("rfcs/" if cid.startswith("RFC-") else "issues/") + cid + ".md",
                "wrong locator",
            )
            state["items"][cid].update(
                **doc,
                status="published" if cid.startswith("RFC-") else "ready",
                version=2,
            )
        entry["published"] = True
    return dict(map=entry["map"])


def transaction(db, config, actor, request):
    db.execute("BEGIN IMMEDIATE")
    state = json.loads(db.execute("SELECT data FROM realm").fetchone()[0])
    role = config["sessions"][actor]
    action = request["action"]
    result = None
    if action != "read":
        key = request["key"]
        require(isinstance(key, str) and 0 < len(key) <= 128, "operation key required")
        prior = db.execute(
            "SELECT fingerprint,receipt FROM operations WHERE actor=? AND key=?",
            (actor, key),
        ).fetchone()
        if action == "lookup":
            result = json.loads(prior[1]) if prior else None
        elif prior:
            require(
                prior[0] == digest(encode(request)),
                "operation key conflict: " + prior[0],
            )
            result = json.loads(prior[1])
        else:
            require(
                request["realm"] == state["realm"]
                and request["project"] == state["project"]
                and request["epoch"] == state["epoch"],
                "wrong authority",
            )
            require(role in ("worker", "coordinator"), "read only")
            check_writer(config)
            if action in shared_claims.ACTIONS:
                effect = shared_claims.transition(state, actor, role, request, config)
            else:
                effect = apply(state, actor, role, request)
            result = dict(
                actor=actor,
                key=key,
                action=action,
                epoch=state["epoch"],
                time=time.time(),
                result=effect,
            )
            db.execute(
                "INSERT INTO operations VALUES(?,?,?,?)",
                (actor, key, digest(encode(request)), encode(result)),
            )
            db.execute("UPDATE realm SET data=?", (encode(state),))
    for cid, item in state["items"].items():
        item["eligible"] = (
            item["status"] == "ready"
            and shared_claims.evidence.conditions(state, cid) is not None
        )
    return dict(
        schema="shared-board.v1", as_of=time.time(), receipt=result, current=state
    )


def receive(conn):
    with conn.makefile("rb") as reader:
        data = reader.readline(8 * LIMIT + 1)
    require(data.endswith(b"\n"), "connection lost or message too large")
    return json.loads(data)


def check_writer(cfg):
    # Only the disposable cutover course enrolls a legacy board. A missing
    # or frozen lock never re-enables this writer, even after a restart.
    if "rehearsal" in cfg:
        lock = Path(cfg["rehearsal"]["lock"])
        require(
            lock.is_file()
            and not lock.is_symlink()
            and lock.read_text() == digest(encode(cfg)),
            "shared writer fenced",
        )


def initialize(db, cfg, seed=None):
    with db:
        db.execute("CREATE TABLE IF NOT EXISTS realm(data BLOB)")
        db.execute(
            "CREATE TABLE IF NOT EXISTS operations(actor,key,fingerprint,receipt,PRIMARY KEY(actor,key))"
        )
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT data FROM realm").fetchone()
        if row:
            require(
                seed is None
                and json.loads(row[0])["configuration"] == digest(encode(cfg)),
                "changed authority configuration",
            )
            return
        if "rehearsal" in cfg:
            require(
                seed and digest(encode(seed)) == cfg["rehearsal"]["snapshot"],
                "verified legacy snapshot required",
            )
        state = dict(
            configuration=digest(encode(cfg)),
            realm=cfg["realm"],
            project=cfg["project"],
            prefix=cfg["prefix"],
            epoch=uuid.uuid4().hex,
            next=cfg["next"],
            items=seed or {},
            sources={},
        )
        db.execute("INSERT INTO realm VALUES(?)", (encode(state),))


def serve(directory):
    # One socket per assigned session. Local OS account and private directory
    # are the trust boundary. The client cannot set actor or role in the payload.
    require(
        directory.stat().st_uid == os.getuid()
        and directory.stat().st_mode & 0o077 == 0,
        "private local directory required",
    )
    cfg = json.loads((directory / "config.json").read_text())
    require(re.fullmatch("[A-Z]{2,8}", cfg["prefix"]), "invalid prefix")
    if "rehearsal" in cfg:
        require(
            str(directory.resolve()) == cfg["rehearsal"]["directory"],
            "unselected store",
        )
        check_writer(cfg)
    with ExitStack() as stack:
        selector = stack.enter_context(selectors.DefaultSelector())
        for actor in cfg["sessions"]:
            require(re.fullmatch("[a-z0-9-]{1,24}", actor), "bad session")
            endpoint = directory / actor
            sock = stack.enter_context(socket.socket(socket.AF_UNIX))
            sock.bind(str(endpoint))
            stack.callback(endpoint.unlink, missing_ok=True)
            sock.listen()
            selector.register(sock, selectors.EVENT_READ, actor)
        db = sqlite3.connect(directory / "board.sqlite")
        stack.callback(db.close)
        initialize(db, cfg)
        print("ready", flush=True)
        while True:
            for key, _ in selector.select():
                with key.fileobj.accept()[0] as conn:
                    conn.settimeout(5)
                    try:
                        request = receive(conn)
                        with db:
                            response = transaction(db, cfg, key.data, request)
                    except (
                        ValueError,
                        KeyError,
                        TypeError,
                        AttributeError,
                        OSError,
                        sqlite3.Error,
                    ) as error:
                        response = dict(error=str(error), ownership="unknown")
                    try:
                        conn.sendall(encode(response) + b"\n")
                    except OSError:
                        pass


def exchange(endpoint, request):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(8)
        client.connect(str(endpoint))
        client.sendall(encode(request) + b"\n")
        response = receive(client)
        if "error" in response:
            raise ValueError(response["error"])
        return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "serve",
            *sorted(shared_claims.ACTIONS),
            "read",
            "lookup",
            "reserve",
            "render",
            "publish",
            "resolve",
            "retire",
            "offline",
            "replay",
        ],
    )
    parser.add_argument("endpoint", type=Path)
    for flag in ("source", "root", "journal", "output", "snapshot"):
        parser.add_argument("--" + flag, type=Path)
    for flag in (
        "candidate",
        "path",
        "namespace",
        "to",
        "evidence",
        "ref",
        "commit",
        "id",
        "reason",
        "key",
    ):
        parser.add_argument("--" + flag)
    a = parser.parse_args()
    if a.action == "serve":
        return serve(a.endpoint)
    if a.action == "offline":
        snapshot = json.loads(a.snapshot.read_text())
        print(
            json.dumps(
                dict(
                    as_of=snapshot["as_of"],
                    age_seconds=time.time() - snapshot["as_of"],
                    ownership="unknown",
                    snapshot=snapshot["current"],
                )
            )
        )
        return
    if a.action in ("read", "lookup"):
        reply = exchange(a.endpoint, dict(action=a.action, key=a.key))
        if a.snapshot:
            persist(a.snapshot, reply)
    elif a.action == "replay":
        saved = json.loads(a.journal.read_text())
        require(saved["endpoint"] == str(a.endpoint.resolve()), "wrong session")
        reply = exchange(a.endpoint, saved["request"])
    else:
        state = exchange(a.endpoint, dict(action="read"))["current"]
        payload = {}
        if a.action in shared_claims.ACTIONS:
            require(a.snapshot, "supply last verified snapshot")
            payload = shared_claims.prepare(a, json.loads(a.snapshot.read_text()))
        if a.action == "resolve":
            loc = state["items"][a.id]["locator"]
            check, data = locate(a.root, loc["ref"], loc["commit"], loc["path"])
            require(check == loc, "unavailable pinned body")
            print(json.dumps(dict(locator=loc, body=data.decode())))
            return
        if a.action == "reserve":
            payload["source"] = read_source(a.source)[0]
        if a.action in ("render", "publish"):
            info = read_source(a.source)[0]
            entry = state["sources"][info["namespace"]]
            require(info == entry["source"], "source mismatch")
            if a.action == "render":
                files = render(a.source, entry["map"])
                for name, data in files.items():
                    path = board_model.safe_path(
                        a.output.resolve(), a.output.resolve() / name
                    )
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if path.exists():
                        require(path.read_bytes() == data, "existing edit: " + name)
                    else:
                        with path.open("xb") as f:
                            f.write(data)
                print(json.dumps(list(files)))
                return
            payload = publication(a.root, a.source, entry, a.ref, a.commit)
        if a.action == "retire":
            payload = dict(namespace=a.namespace, reason=a.reason)
        require(a.key and a.journal, "supply key and private journal path")
        request = dict(
            action=a.action,
            key=a.key,
            realm=state["realm"],
            project=state["project"],
            epoch=state["epoch"],
            **payload,
        )
        persist(a.journal, dict(endpoint=str(a.endpoint.resolve()), request=request))
        reply = exchange(a.endpoint, request)
    print(json.dumps(reply))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
        sqlite3.Error,
    ) as error:
        print(json.dumps(dict(error=str(error), ownership="unknown")))
        raise SystemExit(1)
