"""Optional read-only adapters and evidence-based guidance proposals."""

import argparse
import json
from pathlib import Path

from agent_docs import Sources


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


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--policy", default=".curator.json")
    a = p.parse_args()
    files = Sources(a.root.resolve(strict=True), None)
    policy = json.loads(files.read(a.policy))
    records = inventory(files, policy)
    print(json.dumps(records, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError) as e:
        print(json.dumps(dict(error=str(e))))
        raise SystemExit(1)
