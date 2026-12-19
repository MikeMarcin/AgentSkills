"""Portable local guidance. Reads only explicitly selected roots and Git objects."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import posixpath
import re
from urllib.parse import unquote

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
                    START.encode() if item["path"] == "AGENTS.md" else encoded_default()
                )
    return changes


EXCLUDE = {
    ".git",
    ".history",
    "build",
    "vendor",
    "node_modules",
    "__pycache__",
    ".cache",
    ".venv",
}
MAX_BYTES = 512 * 1024


class Sources:
    def __init__(self, root, rev):
        self.root = root
        self.revision = (
            self.git("rev-parse", "--verify", "--end-of-options", rev + "^{commit}")
            .decode()
            .strip()
            if rev
            else None
        )
        self.cache = {}

    def git(self, *args):
        return subprocess.run(
            ["git", "--no-replace-objects", "-C", self.root, *args],
            check=True,
            capture_output=True,
            timeout=10,
        ).stdout

    def read(self, name):
        if name in self.cache:
            return self.cache[name]
        if len(self.cache) >= 128:
            raise ValueError("source count exceeds 128")
        if EXCLUDE.intersection(name.split("/")):
            raise ValueError(f"excluded source {name}")
        # Revision reads depend solely on the selected tree.
        if self.revision:
            if (
                name.startswith("/")
                or ":" in name
                or "\\" in name
                or set(name.split("/")) & {"", ".", ".."}
            ):
                raise ValueError("invalid revision path " + name)
            entry = self.git(
                "--literal-pathspecs", "ls-tree", "-z", self.revision, "--", name
            )
            if not entry:
                return None
            mode, kind, oid = entry.split(b"\t", 1)[0].split()
            if mode not in (b"100644", b"100755") or kind != b"blob":
                raise ValueError("not ordinary file " + name)
            if int(self.git("cat-file", "-s", oid)) > MAX_BYTES:
                raise ValueError("oversize " + name)
            raw = self.git("cat-file", "blob", oid)
        else:
            path = local(self.root, name)
            if not path.exists():
                return None
            if not path.is_file() or path.stat().st_size > MAX_BYTES:
                raise ValueError("not a bounded file " + name)
            raw = path.read_bytes()
        self.cache[name] = raw
        return raw

    def descriptor(self, name):
        raw = self.read(name)
        if raw is None:
            raise ValueError(f"missing {name}")
        return dict(path=name, sha256=sha(raw), revision=self.revision or "working")


def check_links(files, name, text, issues):
    for line, body in enumerate(text.splitlines(), 1):
        for target in re.findall(r"\[[^]]*\]\(([^)]+)\)", body):
            if re.match(r"^[A-Za-z]+:", target):
                continue
            relative, _, anchor = unquote(target).partition("#")
            location = f"{name}:{line}"
            try:
                if relative.startswith("/") or "\\" in relative:
                    raise ValueError("absolute or escaped path")
                path = (
                    posixpath.normpath(
                        posixpath.join(posixpath.dirname(name), relative)
                    )
                    if relative
                    else name
                )
                raw = files.read(path)
                if raw is None:
                    raise ValueError("missing link target")
                if anchor and not re.fullmatch(r"L[1-9]\d*", anchor):
                    headings = re.findall(r"^#+\s+(.+)$", raw.decode(), re.M)
                    if anchor not in [
                        re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                        for h in headings
                    ]:
                        raise ValueError("missing section")
                elif anchor and int(anchor[1:]) > len(raw.splitlines()):
                    raise ValueError("lost line anchor")
            except ValueError as e:
                issues.append(f"{location} {target}: {e}")


def context(files, path, task):
    cfg = json.loads(files.read(CONFIG) or encoded_default())
    if cfg["schema"] != DEFAULT["schema"]:
        raise ValueError("unknown configuration")
    budget = cfg.get("budget", 12000)
    if not isinstance(budget, int) or not 0 < budget <= 100000:
        raise ValueError("invalid budget")
    parts = path.split("/")
    if set(parts) & (EXCLUDE | {"", ".", ".."}) or "\\" in path or ":" in path:
        raise ValueError("invalid target")
    rules = {}
    issues = []
    matches = []
    sources = []
    for i in range(len(parts)):
        name = "/".join(parts[:i] + ["AGENTS.md"])
        if files.read(name) is not None:
            sources.append(
                dict(
                    path=name,
                    scope="/".join(parts[:i]),
                    kind="instructions",
                    status="current",
                )
            )
    sources.extend(cfg["sources"])
    for spec in sources:
        scope = spec.get("scope", "")
        if scope and not (path == scope or path.startswith(scope + "/")):
            continue
        if spec.get("tasks") and task not in spec["tasks"]:
            continue
        name = spec["path"]
        if spec.get("status") in ("historical", "superseded"):
            continue
        if spec.get("status") != "current":
            issues.append(name + ": unclassified, review before use")
            continue
        try:
            identity = files.descriptor(name)
            raw = files.read(name)
            if spec.get("sha256", identity["sha256"]) != identity["sha256"]:
                issues.append(name + ": changed provenance")
            for anchor in spec.get("anchors", []):
                evidence = files.descriptor(anchor["path"])
                if anchor["text"].encode() not in files.read(anchor["path"]):
                    issues.append(name + ": lost anchor " + anchor["path"])
                if anchor.get("sha256", evidence["sha256"]) != evidence["sha256"]:
                    issues.append(name + ": changed source " + anchor["path"])
            text = raw.decode()
            check_links(files, name, text, issues)
            sections = re.split(r"(?m)(?=^## )", text)
            for section in sections:
                header = section.partition("\n")[0].removeprefix("## ").strip()
                if header.startswith("Task: ") and header[6:] != task:
                    continue
                if not section.strip():
                    continue
                for key, value in re.findall(r"(?m)^Rule ([\w.-]+) = (.+)$", section):
                    if key in rules and rules[key][0] != value:
                        issues.append(
                            f"conflict {key}: {rules[key][1]} and {name} ({header})"
                        )
                    rules[key] = (value, name)
                budget -= len(section)
                if budget < 0:
                    issues.append(name + ": context budget exceeded")
                    break
                matches.append(
                    dict(
                        identity,
                        section=header if section.startswith("#") else "intro",
                        scope=scope or ".",
                        reason=spec.get("kind", "registered source")
                        + (
                            " for " + task
                            if spec.get("tasks") or header.startswith("Task: ")
                            else " inherited"
                        ),
                        text=section.strip(),
                    )
                )
        except ValueError as error:
            issues.append(f"{name}: {error}")
    if not matches:
        issues.append("no applicable guidance")
    return dict(matches=matches, issues=issues)


def encoded_default():
    return (json.dumps(DEFAULT, indent=2) + "\n").encode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    cmd = p.add_subparsers(dest="action", required=True)
    cmd.add_parser("scaffold").add_argument("--apply", action="store_true")
    for action in ("context", "validate"):
        read = cmd.add_parser(action)
        read.add_argument("path")
        read.add_argument("--task", required=True)
        read.add_argument("--rev")
    args = p.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        p.error("root must be a directory")
    if args.action == "scaffold":
        result = scaffold(root, args.apply)
    else:
        result = context(Sources(root, args.rev), args.path, args.task)
        if result["issues"]:
            print(json.dumps(result))
            raise SystemExit(2)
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
