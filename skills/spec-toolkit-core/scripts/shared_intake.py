"""Trusted local Git adapter for the opt-in pilot. No checkout paths cross the socket."""

import hashlib
import json
from pathlib import Path
import re
import subprocess
import uuid

import board_model as board
from milestone_plan import load_plan
from milestone_plan_contract import remap_plan
from project_config import git_environment


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def read_source(path):
    """Single saved draft or an extracted portable source. Ignore transport metadata."""
    root = Path(path)
    documents = {}
    if root.is_file():
        files = [root]
        base = root.parent
        plan = None
    else:
        base = root
        files = sorted(p for p in root.rglob("*") if not p.is_dir())
        plans = [p for p in files if p.name == "milestone-plan.json"]
        require(plans == [base / "milestone-plan.json"], "expected one root plan")
        plan = load_plan(plans[0])
    hashes = {}
    for p in files:
        board.safe_path(base, p)
        name = p.relative_to(base).as_posix() if plan else "draft.md"
        data = p.read_bytes()
        hashes[name] = digest(data)
        if plan and not (p.suffix == ".md" and p.parent.name in ("issues", "rfcs")):
            continue
        matter = board.parse_matter(data, p)
        fields = matter.values
        identity = fields["id"]
        require(identity not in documents, "duplicate placeholder")
        if not board.RFC_RE.fullmatch(identity):
            require(
                not board.schema_errors(fields, p, {})
                and fields["status"] == "Backlog",
                "expected Backlog card",
            )
        documents[identity] = (p, matter)
    require(documents, "empty filing")
    if plan:
        namespace = "pack:" + plan["id"]
        require(
            set(documents)
            == set(plan["scope"].get("issues", []) + plan["scope"].get("rfcs", [])),
            "incomplete scope",
        )
    else:
        namespace = "file:" + str(uuid.UUID(fields["metadata"]["filing_id"]))
    refs = {
        k: sum(
            (m.values.get(f, []) for f in ("rfcs", "depends_on", "closeout_for")), []
        )
        for k, (_, m) in documents.items()
    }
    return (
        dict(namespace=namespace, digest=digest(encode(hashes)), references=refs),
        documents,
        plan,
    )


def render(source, mapping):
    """The source stays immutable. Only a stable Git body and typed plan are emitted."""
    info, docs, plan = read_source(source)
    require(set(mapping) == set(docs), "incomplete map")
    paths = {
        k: ("rfcs/" if k.startswith("RFC-") else "issues/") + v + ".md"
        for k, v in mapping.items()
    }
    result = {}
    for old, (path, matter) in docs.items():
        text = matter.updated(
            {"status": None} if not old.startswith("RFC-") else {}
        ).decode()
        for key, (other, _) in docs.items():
            target = paths[key]
            if path.parent == other.parent:
                target = target.split("/")[-1]
            else:
                target = "../" + target
            text = text.replace(
                "]("
                + (
                    "../" + other.parent.name + "/"
                    if path.parent != other.parent
                    else ""
                )
                + other.name,
                "](" + target,
            )
        text = re.sub(
            r"(?<![A-Z0-9-])(?:RFC-)?[A-Z]{2,8}(?:-[A-Z]{2,8})?-\d{4}(?!\d)",
            lambda m: mapping.get(m[0], m[0]),
            text,
        )
        result[paths[old]] = text.encode()
    if plan:
        result["milestone-plan.json"] = encode(remap_plan(plan, mapping)) + b"\n"
    return result


def git(root, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        check=True,
        capture_output=True,
        env=git_environment(),
        timeout=15,
    ).stdout


def locate(root, ref, commit, path):
    require(
        ref.startswith("refs/heads/")
        and re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", commit),
        "pinned local branch required",
    )
    git(root, "check-ref-format", ref)
    git(root, "merge-base", "--is-ancestor", commit, ref)
    entry = git(root, "ls-tree", commit, "--", path).decode().strip().split()
    require(
        len(entry) == 4 and entry[0] == "100644" and entry[3] == path,
        "expected ordinary Git body",
    )
    data = git(root, "cat-file", "blob", entry[2])
    return dict(
        ref=ref, commit=commit, path=path, blob=entry[2], sha256=digest(data)
    ), data


def publication(root, source, reservation, ref, commit):
    info, _, _ = read_source(source)
    require(info == reservation["source"], "source changed")
    expected = render(source, reservation["map"])
    docs = {}
    for path, body in expected.items():
        locator, data = locate(root, ref, commit, path)
        require(data == body, "unverified publication: " + path)
        if path == "milestone-plan.json":
            continue
        fields = board.parse_matter(data, Path(path)).values
        docs[fields["id"]] = dict(
            locator=locator,
            depends_on=fields.get("depends_on", []),
            edges=fields.get("metadata", {}).get("edges", []),
            external=fields.get("external_depends_on", []),
        )
    return dict(namespace=info["namespace"], documents=docs)
