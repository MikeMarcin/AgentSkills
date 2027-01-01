"""Create one portable Backlog card without contacting a tracker."""

import argparse
import json
from pathlib import Path
import re
import uuid

NAME = re.compile(r"(?=\S*\d)[A-Z][A-Za-z0-9]*(?:[-._][A-Za-z0-9]+)*")


def spec_link(value):
    """Read docs/export.md or docs/export.md#EXP-1,EXP-3. The checks are optional."""
    path, mark, names = value.partition("#")
    checks = names.split(",") if mark else []
    if re.search(r"[\\:]|^/|(^|/)(\.{0,2}|\.git)(/|$)", path) or not all(
        map(NAME.fullmatch, checks)
    ):
        raise argparse.ArgumentTypeError(
            "use a path inside the product repository, such as docs/export.md#EXP-1,EXP-3"
        )
    return {"path": path, **({"checks": checks} if checks else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    for name in ("title", "scope", "check", "origin", "epic", "initiative"):
        parser.add_argument("--" + name, required=name in ("title", "scope", "check"))
    parser.add_argument(
        "--spec",
        action="append",
        type=spec_link,
        metavar="PATH[#CHECK,...]",
        help="A spec this issue serves and the named checks it delivers",
    )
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
    if args.spec:
        meta["specs"] = args.spec
        if len({link["path"] for link in args.spec}) != len(args.spec):
            parser.error("name each spec once, with all of its checks")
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
