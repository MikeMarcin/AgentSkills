"""Reviewable deletion patches only. Operates on explicit historical versions."""

import argparse
import json
from pathlib import Path
import subprocess
import time

from agent_docs import local, sha
from curator import require
from history import CATALOG, git, encode, retrieve, immutable


def restore(rows, dest):
    outputs = {}
    for item, body in rows.values():
        path = local(dest, item["path"])
        require(
            path not in outputs and (not path.exists() or path.read_bytes() == body),
            "restore collision",
        )
        outputs[path] = body
    for path, data in outputs.items():
        immutable(path, data)
        require(path.read_bytes() == data, "restore mismatch")
    return {str(p.relative_to(dest)): sha(data) for p, data in outputs.items()}


def inbound(root, paths):
    links = []
    for name in git(root, "ls-files", "-z").decode().split("\0"):
        if not name or name.startswith(".history/") or name in paths:
            continue
        source = local(root, name)
        require(source.is_file(), "unresolved reference source")
        if source.suffix not in (".md", ".txt", ".json", ".rst", ".html"):
            continue
        data = source.read_text(encoding="utf8")
        for target in paths:
            if Path(target).name in data:
                links.append([name, target])
    return links


def verified(root, plan, cache):
    rows, report = retrieve(
        root, plan["project"], plan["access"], cache, budget=plan["budget"]
    )
    require(report["complete"], "incomplete archive verification")
    requested = plan["records"]
    require(requested and set(requested) <= rows.keys(), "missing record")
    selected = {key: rows[key] for key in requested}
    paths = {item["path"]: item["sha256"] for item, _ in selected.values()}
    require(len(paths) == len(requested), "ambiguous paths")
    return selected, dict(
        catalog=sha(local(root, CATALOG).read_bytes()),
        plan=sha(encode(plan)),
        paths=paths,
        bytes=sum(len(raw) for _, raw in selected.values()),
        fetch_bytes=report["estimated_bytes"],
    )


def preview(root, plan, cache):
    records, evidence = verified(root, plan, cache)
    evidence.update(
        inbound=inbound(root, evidence["paths"]),
        reason="verified historical records with retained aliases",
        restore=list(evidence["paths"]),
    )
    for name, expected in evidence["paths"].items():
        require(
            sha(local(root, name).read_bytes()) == expected, "source drift: " + name
        )
    return evidence


def prove(root, plan, cache, dest):
    require(
        not dest.is_relative_to(root) and dest.is_dir() and not any(dest.iterdir()),
        "need an empty external restore root",
    )
    require(not git(root, "status", "--porcelain"), "verification checkout changed")
    rows, receipt = verified(root, plan, cache)
    require(restore(rows, dest) == receipt["paths"], "failed restoration")
    receipt.update(
        reader=sha(str(root).encode()),
        revision=git(root, "rev-parse", "HEAD").decode().strip(),
    )
    return receipt


def patch(root, plan, cache, proof, now):
    evidence = preview(root, plan, cache)
    require(not evidence["inbound"], "repair inbound references first")
    require(
        plan.get("grace_seconds", 0) > 0
        and plan.get("reviewed_at", 0) > 0
        and now >= plan["reviewed_at"] + plan["grace_seconds"],
        "grace policy missing or active",
    )
    require(
        plan.get("approved") is True
        and plan.get("pending") is False
        and plan.get("resolved") is True,
        "unresolved work",
    )
    require(
        proof["reader"] != sha(str(root).encode())
        and all(
            proof[k] == evidence[k]
            for k in ("paths", "plan", "catalog", "bytes", "fetch_bytes")
        ),
        "independent verification required",
    )
    require(not git(root, "status", "--porcelain"), "review current edits separately")
    require(
        git(root, "show", proof["revision"] + ":" + CATALOG)
        == local(root, CATALOG).read_bytes(),
        "unpublished catalog",
    )
    chunks = []
    for name in evidence["paths"]:
        result = subprocess.run(
            [
                "git",
                "-C",
                root,
                "diff",
                "--no-index",
                "--no-ext-diff",
                "--binary",
                "--",
                name,
                "/dev/null",
            ],
            capture_output=True,
            timeout=10,
        )
        require(
            result.returncode == 1 and b"deleted file mode" in result.stdout,
            "expected removal diff",
        )
        chunks.append(result.stdout)
    return b"".join(chunks)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["preview", "verify", "patch", "restore"])
    for name in ("root", "plan", "cache", "proof", "output"):
        p.add_argument(
            "--" + name, type=Path, required=name in ("root", "plan", "cache")
        )
    a = p.parse_args()
    root = a.root.resolve(strict=True)
    cache = a.cache.resolve(strict=True)
    plan = json.loads(a.plan.read_bytes())
    start = time.monotonic()
    if a.action == "preview":
        result = preview(root, plan, cache)
    elif a.action == "verify":
        result = prove(root, plan, cache, a.output.resolve(strict=True))
        immutable(a.proof, encode(result))
    elif a.action == "patch":
        diff = patch(root, plan, cache, json.loads(a.proof.read_bytes()), time.time())
        immutable(a.output, diff)
        result = dict(patch=str(a.output), sha256=sha(diff))
    else:
        selected, _ = verified(root, plan, cache)
        result = dict(restored=restore(selected, a.output.resolve(strict=True)))
    print(json.dumps(dict(result, seconds=time.monotonic() - start)))


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        KeyError,
        ValueError,
        TypeError,
        AttributeError,
        subprocess.SubprocessError,
    ) as error:
        print(json.dumps(dict(error=str(error))))
        raise SystemExit(1)
