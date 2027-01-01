"""Local integration adapter. Only the reconciliation session may ingest evidence."""

import json
from pathlib import Path
import re

from shared_intake import require, digest, locate, git, encode


def review(path, project, candidate):
    path = Path(path)
    receipt = json.loads(path.read_bytes())
    scope = receipt["scope"]
    require(
        receipt["schema"] == "review.handback.v1" and scope["project"] == project,
        "wrong project or format",
    )
    require(
        json.loads((path.parent / "route.json").read_bytes()) == scope, "wrong route"
    )
    require(path == max(path.parent.glob("handback-*.json")), "superseded evidence")
    data = path.with_suffix(".archive").read_bytes()
    require(digest(data) == receipt["archive_sha256"], "damaged handback")
    archive = json.loads(data)
    require(
        archive["id"] == scope["session"]
        and archive["handed_back"]
        and archive["sequence"] == receipt["sequence"]
        and archive["events"][-1]["kind"] == "handed-back",
        "unbound export",
    )
    item = archive["candidates"][candidate]
    (pin,) = [p for p in receipt["candidates"] if p["id"] == candidate]
    require(
        pin["fingerprint"] == item["fingerprint"]
        and pin["material"] == digest(item["document"].encode())
        and pin["revision"] == item["revision"],
        "wrong material",
    )
    decision = item.get("decision")
    if decision:
        require(
            decision["candidate"] == candidate
            and decision["fingerprint"] == pin["fingerprint"],
            "unbound answer",
        )
    return dict(
        kind="review",
        candidate=pin["material"],
        accepted=bool(decision and decision["outcome"] == "accept"),
        sequence=receipt["sequence"],
        session=scope["session"],
        origin=scope["origin"],
        review=scope["review"],
        receipt=digest(path.read_bytes()),
        fingerprint=pin["fingerprint"],
    )


def landing(root, ref, commit, path, check):
    require(
        re.fullmatch(r"[a-zA-Z0-9_./-]+", path)
        and ".." not in path.split("/")
        and not path.startswith("/"),
        "unsafe path",
    )
    require(check and check.strip(), "verified checks required")
    require(
        git(root, "rev-parse", "--verify", ref).decode().strip() == commit,
        "not current integration head",
    )
    locator, _ = locate(root, ref, commit, path)
    return dict(
        kind="landing",
        candidate=locator["sha256"],
        accepted=True,
        locator=locator,
        checks=check,
    )


def ingest(row, proof, config):
    kind = proof["kind"]
    if kind == "review":
        require(
            all(proof[k] == v for k, v in config["review"].items())
            and config["review"].keys() >= {"origin", "review", "session"},
            "untrusted review source",
        )
        prior = row.get("review")
        if prior:
            require(
                proof == prior or proof["sequence"] > prior["sequence"],
                "stale handback",
            )
    else:
        require(
            kind == "landing" and proof["locator"]["ref"] == config["integration"],
            "wrong integration ref",
        )
    row[kind] = proof


def conditions(state, cid):
    items = state["items"]
    seen = set()

    def acyclic(node, stack):
        if node in stack or node not in items:
            return False
        if node in seen:
            return True
        row = items[node]
        refs = row.get("depends_on", []) + [e["target"] for e in row.get("edges", [])]
        if not all(acyclic(x, stack | {node}) for x in refs):
            return False
        seen.add(node)
        return True

    row = items[cid]
    if not acyclic(cid, set()) or row.get("external"):
        return None
    facts = []
    for other in row.get("depends_on", []):
        target = items[other]
        if target["status"] != "done":
            return None
        facts.append(
            (other, "done", target.get("completed_version", target["version"]))
        )
    for edge in row.get("edges", []):
        target = items[edge["target"]]
        if edge["kind"] not in ("review", "landing"):
            return None
        proof = target.get(edge["kind"])
        if (
            not proof
            or not proof["accepted"]
            or proof["candidate"] != edge["candidate"]
        ):
            return None
        facts.append((target["id"], target["locator"]["blob"], proof))
    return digest(encode(facts))
