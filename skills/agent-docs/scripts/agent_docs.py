"""Portable local guidance. Reads only explicitly selected roots and Git objects."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

CONFIG = ".agent-docs.json"
DEFAULT = {"schema": "agent-docs.v1", "sources": [], "budget": 12000}
START = """# Working here

Check the nearest instructions before editing. Keep unrelated files intact.
Run the smallest check that demonstrates the change and report what remains unverified.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def local(root, name):
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError(f"invalid local path {name!r}")
    path = root
    for part in name.split("/"):
        if part in ("", ".", "..", ".git"):
            raise ValueError(f"path escapes scope: {name}")
        path = path / part
        if path.is_symlink():
            raise ValueError(f"linked path: {name}")
    return path


def scaffold(root, apply):
    changes = []
    for name, body, purpose in (
        (CONFIG, json.dumps(DEFAULT, indent=2) + "\n", "Register current guidance"),
        ("AGENTS.md", START, "Set repository-wide safeguards"),
    ):
        path = local(root, name)
        if path.exists():
            if not path.is_file() or (
                name == CONFIG
                and json.loads(path.read_bytes()).get("schema") != DEFAULT["schema"]
            ):
                changes.append(dict(path=name, action="conflict", purpose=purpose))
            continue
        changes.append(
            dict(path=name, action="create", purpose=purpose, sha256=sha(body.encode()))
        )
    if apply:
        if any(item["action"] == "conflict" for item in changes):
            raise ValueError("resolve scaffold conflicts first")
        for item in changes:
            with local(root, item["path"]).open("xb") as f:
                f.write(
                    START.encode()
                    if item["path"] == "AGENTS.md"
                    else (json.dumps(DEFAULT, indent=2) + "\n").encode()
                )
    return changes


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    cmd = p.add_subparsers(dest="action", required=True)
    cmd.add_parser("scaffold").add_argument("--apply", action="store_true")
    args = p.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        p.error("root must be a directory")
    result = scaffold(root, args.apply)
    print(json.dumps(result))


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as error:
        print(json.dumps({"error": str(error)}))
        raise SystemExit(1)
