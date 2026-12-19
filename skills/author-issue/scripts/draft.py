"""Create one portable Backlog card without contacting a tracker."""

import argparse
import json
from pathlib import Path
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for name in ("title", "scope", "check", "origin", "epic", "initiative"):
        parser.add_argument("--" + name, required=name in ("title", "scope", "check"))
    args = parser.parse_args()
    if (
        not all(x.strip() for x in (args.title, args.scope, args.check))
        or len(args.title.splitlines()) != 1
    ):
        parser.error("provide a single-line title and nonempty scope and check")
    meta = {
        k: v
        for k, v in vars(args).items()
        if k in ("origin", "epic", "initiative") and v
    }
    meta["filing_id"] = str(uuid.uuid4())
    fields = dict(
        schema="implement-rfc.card.v1",
        id="DRAFT-0001",
        title=args.title,
        status="Backlog",
        rfcs=[],
        depends_on=[],
        metadata=meta,
    )
    with args.output.open("x", encoding="utf8", newline="\n") as out:
        print("---", file=out)
        for k, v in fields.items():
            print(k + ":", json.dumps(v), file=out)
        print(
            f"---\n\n# {args.title}\n\n{args.scope}\n\n## Verify\n\n{args.check}",
            file=out,
        )
    print(json.dumps(meta))


if __name__ == "__main__":
    main()
