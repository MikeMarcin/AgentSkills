"""Evaluate finite paired trials against an immutable brief. Never runs workload code."""

import argparse
import hashlib
import json
import math
from pathlib import Path
from statistics import median


def check(ok, message):
    if not ok:
        raise ValueError(message)


def text(record, names):
    for name in names.split():
        check(
            isinstance(record.get(name), str) and record[name].strip(),
            "missing " + name,
        )


def digest(data):
    return hashlib.sha256(data).hexdigest()


def number(value):
    check(
        type(value) in (int, float) and math.isfinite(value) and value >= 0,
        "invalid measurement",
    )
    return value


def put(path, record):
    with path.open("x", encoding="utf8") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")


def brief(b):
    text(
        b, "id workload dataset machine build metric unit revision procedure direction"
    )
    check(b["direction"] in ("lower", "higher"), "unknown direction")
    check(
        type(b["attempts"]) == int and 0 < b["attempts"] <= 1000,
        "invalid attempt limit",
    )
    check(
        b["baseline"] and median([number(v) for v in b["baseline"]]) > 0,
        "collect comparable baseline",
    )
    for k in ("max_minutes", "target", "tolerance", "max_drift", "memory_mib"):
        number(b[k])
    check(b["max_minutes"] > 0, "missing budget")
    return b


def evaluate(root, trial):
    raw = (root / "brief.json").read_bytes()
    b = brief(json.loads(raw))
    previous = sorted(root.glob("trial-*.json"))
    n = len(previous) + 1
    if previous:
        last = json.loads(previous[-1].read_bytes())
        check(
            last["brief_sha256"] == digest(raw), "brief changed, start a linked study"
        )
        check(not last["stop"], "stop rule already met")
        check(trial["minutes"] >= last["trial"]["minutes"], "elapsed time regressed")
    text(trial, "hypothesis change patch applicability retest")
    check(trial["brief_sha256"] == digest(raw), "wrong brief")
    check(
        n <= b["attempts"] and number(trial["minutes"]) <= b["max_minutes"],
        "budget exhausted",
    )
    check(type(trial["equal_output"]) == bool, "missing correctness check")
    baseline = median(b["baseline"])
    controls = [number(x) for x in trial["control"]]
    samples = [number(x) for x in trial["samples"]]
    check(
        len(controls) == len(samples) == len(b["baseline"]), "incomplete paired series"
    )
    observed = median(samples)
    comparable = abs(median(controls) - baseline) <= baseline * b[
        "max_drift"
    ] and trial["conditions"] == [
        b[k] for k in ("workload", "dataset", "machine", "build")
    ]
    valid = trial["equal_output"] and number(trial["memory_mib"]) <= b["memory_mib"]
    sign = 1 if b["direction"] == "lower" else -1
    target = sign * (observed - b["target"]) <= b["tolerance"]
    if not comparable:
        outcome = "inconclusive"
    elif not valid:
        outcome = "rejected"
    elif target:
        outcome = "qualified"
    else:
        outcome = "below target"
    stop = (
        "target"
        if outcome == "qualified"
        else "budget"
        if n == b["attempts"] or trial["minutes"] == b["max_minutes"]
        else None
    )
    result = dict(
        schema="improvement.result.v1",
        id=b["id"] + f"/{n}",
        brief_sha256=digest(raw),
        brief=b,
        trial=trial,
        decision=outcome,
        median=observed,
        spread=max(samples) - min(samples),
        effect=observed - baseline if comparable else None,
        stop=stop,
        review=None,
        commit=None,
        landing=None,
    )
    put(root / f"trial-{n:04}.json", result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    sub = p.add_subparsers(dest="action", required=True)
    for op in ("start", "trial"):
        sub.add_parser(op).add_argument("file", type=Path)
    a = p.parse_args()
    record = json.loads(a.file.read_bytes())
    if a.action == "start":
        brief(record)
        a.root.mkdir()
        path = a.root / "brief.json"
        put(path, record)
        result = dict(brief_sha256=digest(path.read_bytes()))
    else:
        result = evaluate(a.root, record)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, TypeError, OSError) as error:
        print(json.dumps(dict(error=str(error))))
        raise SystemExit(1)
