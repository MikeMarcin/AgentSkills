"""Optional read-only adapters and evidence-based guidance proposals."""

import argparse
import json
from pathlib import Path

import difflib
from agent_docs import Sources, local, sha


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(files, policy):
    require(policy["schema"] == "agent-docs.curator.v1", "unknown curator policy")
    records = {}
    for item in policy["inputs"]:
        name = item["path"]
        source = files.descriptor(name)
        kind = item.get("reader", "plain")
        if kind == "plain":
            content = files.read(name).decode()
        elif kind == "handback":
            snapshot = json.loads(files.read(name))
            require(
                snapshot["schema_version"] in (1, 2, 3) and snapshot["handed_back"],
                "expected frozen producer export",
            )
            card = snapshot["candidates"][item["candidate"]]
            content = dict(
                session=snapshot["id"],
                boundary=snapshot["sequence"],
                revision=card["revision"],
                fingerprint=card["fingerprint"],
                decision=card.get("decision"),
                document=card.get("document"),
            )
        else:
            raise ValueError("unsupported evidence reader")
        key = item["id"]
        require(key and key not in records, "conflicting identity")
        records[key] = dict(source=source, content=content, policy=item)
    return records


def propose(files, policy, records):
    """Only an explicit, evidenced overlap may change current guidance."""
    replacements = {}
    proposals = []
    for change in policy["changes"]:
        old, new = change["old"], change["new"]
        require(old not in replacements, "conflicting successors")
        replacements[old] = new
        cursor = new
        while cursor in replacements:
            require(cursor != old, "supersession cycle")
            cursor = replacements[cursor]
        original = records[old]
        replacement = records[new]
        name = change["guide"]
        require(
            name not in {x["source"]["path"] for x in records.values()},
            "immutable evidence",
        )
        identity = files.descriptor(name)
        before = files.read(name).decode()
        prior = change["before"]
        revised = change["after"]
        require(prior and revised and prior != revised, "supply a specific correction")
        if prior not in before and revised in before:
            continue
        require(before.count(prior) == 1, "stale or ambiguous statement")
        scope = change["scope"]
        supported = all(
            change.get(k)
            for k in ("reason", "revision", "impact", "conditions", "scope")
        )
        supported &= (
            original["policy"].get("scope")
            == scope
            == replacement["policy"].get("scope")
        )
        supported &= replacement["policy"].get(
            "status"
        ) == "current" and not change.get("disputed")
        supported &= prior in str(original["content"]) and revised in str(
            replacement["content"]
        )
        if isinstance(replacement["content"], dict):
            supported &= (replacement["content"]["decision"] or {}).get(
                "outcome"
            ) == "accept"
        after = before.replace(prior, revised, 1)
        links = [
            files.descriptor(p)
            for p in policy.get("link_sources", [])
            if name in files.read(p).decode()
        ]
        proposals.append(
            dict(
                action="propose" if supported else "resolve-conflict",
                change=change,
                guide=identity,
                line=before[: before.index(prior)].count("\n") + 1,
                original=original["source"],
                replacement=replacement["source"],
                previous_conditions=original["policy"].get("conditions"),
                retest=original["policy"].get("retest"),
                incoming=links,
                rollback="Revert only the reviewed guidance hunk.",
                diff="".join(
                    difflib.unified_diff(
                        before.splitlines(True),
                        after.splitlines(True),
                        "a/" + name,
                        "b/" + name,
                    )
                ),
            )
        )
    return proposals


def apply(files, proposals, approved):
    require(proposals == approved, "stale approval, preview again")
    require(all(p["action"] == "propose" for p in proposals), "unresolved conflict")
    require(len(proposals) == 1, "review one change at a time")
    item = proposals[0]
    name = item["guide"]["path"]
    change = item["change"]
    path = local(files.root, name)
    with path.open("r+b") as out:
        data = out.read()
        require(sha(data) == item["guide"]["sha256"], "stale guidance")
        out.seek(0)
        out.write(data.replace(change["before"].encode(), change["after"].encode(), 1))
        out.truncate()
    return dict(applied=name)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--policy", default=".curator.json")
    p.add_argument("--propose", action="store_true")
    p.add_argument("--apply-reviewed", type=Path)
    a = p.parse_args()
    files = Sources(a.root.resolve(strict=True), None)
    policy = json.loads(files.read(a.policy))
    records = inventory(files, policy)
    if a.propose or a.apply_reviewed:
        records = propose(files, policy, records)
        if a.apply_reviewed:
            records = apply(files, records, json.loads(a.apply_reviewed.read_bytes()))
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as e:
        print(json.dumps(dict(error=str(e))))
        raise SystemExit(1)
