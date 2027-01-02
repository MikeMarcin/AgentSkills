"""Create one portable Backlog card without contacting a tracker.

An issue that stands alone can be filed as it is. One that belongs to an RFC is imported with it.
"""

import argparse
import json
from pathlib import Path
import uuid

import board_model
import spec_links


def spec_link(value):
    """Read docs/export.md or docs/export.md#EXP-1,EXP-3. The checks are optional."""
    try:
        link = spec_links.parse_link(value)
        spec_links.links({"specs": [link]})
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error))
    return link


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
    parser.add_argument("--rfc", metavar="RFC-DRAFT-NNNN", help="The RFC this issue belongs to")
    parser.add_argument("--id", default="DRAFT-0001", help="With --rfc: its number in the package")
    parser.add_argument(
        "--after", action="append", default=[], metavar="DRAFT-NNNN", help="With --rfc: an issue that has to be finished first"
    )
    parser.add_argument("--closeout", action="store_true", help="With --rfc: also the issue that closes the RFC")
    args = parser.parse_args()
    if (
        not all(x.strip() for x in (args.title, args.scope, args.check))
        or len(args.title.splitlines()) != 1
    ):
        parser.error("provide a single-line title and nonempty scope and check")
    if not args.rfc and (args.id != "DRAFT-0001" or args.after or args.closeout):
        parser.error("--id, --after and --closeout need --rfc")
    for value, pattern in [(args.rfc, board_model.RFC_RE), *((i, board_model.ID_RE) for i in (args.id, *args.after))]:
        if value and not pattern.fullmatch(value):
            parser.error(f"invalid ID {value}")
    meta = {
        k: v
        for k, v in vars(args).items()
        if k in ("origin", "epic", "initiative") and v
    }
    if args.spec:
        meta["specs"] = args.spec
        if len({link["path"] for link in args.spec}) != len(args.spec):
            parser.error("name each spec once, with all of its checks")
    if not args.rfc:
        meta["filing_id"] = str(uuid.uuid4())
    fields = dict(
        schema="implement-rfc.card.v1",
        id=args.id,
        title=args.title,
        status="Backlog",
        rfcs=[args.rfc] if args.rfc else [],
        depends_on=args.after,
        metadata=meta,
    )
    if args.closeout:
        fields["closeout_for"] = [args.rfc]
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
