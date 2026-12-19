"""Read qualified local results and append separate lifecycle observations."""

import argparse
import json
from pathlib import Path

from experiment import check, digest, put, text


def records(root):
    for path in sorted(root.glob("**/trial-*.json")):
        check(not path.is_symlink(), "linked result")
        raw = path.read_bytes()
        result = json.loads(raw)
        check(result["schema"] == "improvement.result.v1", "unsupported result")
        for kind in ("landing", "commit", "review"):
            fact = path.with_suffix("." + kind)
            if fact.exists():
                check(not fact.is_symlink(), "linked observation")
                observation = json.loads(fact.read_bytes())
                check(
                    observation["measurement"] == digest(raw)
                    and observation["kind"] == kind,
                    "changed measurement",
                )
                result[kind] = observation["reference"]
        yield path, result, digest(raw)


def find(root, query):
    for _, result, identity in records(root):
        terms = json.dumps(result, ensure_ascii=False).casefold()
        if all(term in terms for term in query.casefold().split()):
            yield dict(
                result,
                measurement=identity,
                context="historical, check conditions and retest trigger",
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("find").add_argument("query")
    link = sub.add_parser("attach")
    link.add_argument("measurement")
    link.add_argument("kind", choices=("review", "commit", "landing"))
    link.add_argument("reference")
    a = parser.parse_args()
    if a.action == "find":
        print(json.dumps(list(find(a.root, a.query))))
    else:
        matches = [
            path for path, _, identity in records(a.root) if identity == a.measurement
        ]
        check(len(matches) == 1, "ambiguous or unknown measurement")
        fact = dict(measurement=a.measurement, kind=a.kind, reference=a.reference)
        text(fact, "reference")
        put(matches[0].with_suffix("." + a.kind), fact)
        print(json.dumps(fact))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError) as error:
        print(json.dumps(dict(error=str(error))))
        raise SystemExit(1)
