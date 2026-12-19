"""Exercise a committed bundle through the public MASK CLI using only temporary roots."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from project_fixtures import git, init_repo

SOURCE = Path(__file__).resolve().parents[3]
BUNDLE = "agentskills/spec-toolkit"
CORES = [
    "author-issue",
    "author-rfc",
    "implement-rfc",
    "agent-docs",
    "attended-review",
    "improvement",
]


def exercise(base, mask, revision):
    upstream = base / "AgentSkills.git"
    git(base, "clone", "--bare", str(SOURCE), str(upstream))
    git(upstream, "update-ref", "refs/heads/main", revision)
    env = dict(
        os.environ,
        MASK_HOME=str(base / "home"),
        IMPLEMENT_RFC_HOME=str(base / "private"),
        GIT_TERMINAL_PROMPT="0",
        PYTHONDONTWRITEBYTECODE="1",
    )

    def invoke(root, *args, code=0):
        r = subprocess.run(
            [sys.executable, "-B", *args],
            capture_output=True,
            text=True,
            env=env,
            cwd=root,
            timeout=120,
        )
        if r.returncode != code:
            raise RuntimeError((args, r.returncode, r.stderr[-900:], r.stdout[-1200:]))
        return r.stdout

    def cli(root, *args):
        result = json.loads(invoke(root, mask, *args, "--json"))
        assert result["ok"], result
        return result["data"]

    def apply(root, *args):
        args = (*args, "--offline")
        preview = cli(root, *args, "--dry-run")
        assert preview["plan_hash"]
        for action in preview.get("setup", {}).get("actions", []):
            assert "implement-rfc" in json.dumps(action), action
        return cli(root, *args, "--approve-plan", preview["plan_hash"])

    cli(base, "capabilities")
    cli(base, "tap", "agentskills", str(upstream), "--ref", "refs/heads/main")
    cli(base, "tap", "fetch", "agentskills")
    bundle = cli(base, "bundle", "show", BUNDLE)["bundle"]
    assert bundle["commit"] == revision
    expected = set(CORES + ["author-spec", "implement-spec"])
    for name in CORES:
        root = base / name
        init_repo(root, token="demo")
        cli(root, "list")
        apply(root, "install", "agentskills/" + name)
        links = root / ".agents/skills"
        assert {p.name for p in links.iterdir()} == {name}
        skill = links / name
        assert skill.is_symlink()
        if name == "author-issue":
            invoke(
                root,
                skill / "scripts/draft.py",
                "draft.md",
                "--title",
                "Fix help",
                "--scope",
                "Link",
                "--check",
                "Open",
            )
            assert "rfcs: []" in (root / "draft.md").read_text()
        elif name == "author-rfc":
            assert "standing specification" in (skill / "SKILL.md").read_text()
            assert (skill / "assets/rfc.template.md").is_file()
        elif name == "implement-rfc":
            invoke(
                root,
                skill / "scripts/project_config.py",
                "--repo-root",
                root,
                "--compact",
            )
            invoke(root, skill / "scripts/shared_board.py", "--help")
        elif name == "agent-docs":
            for _ in range(2):
                invoke(
                    root,
                    skill / "scripts/agent_docs.py",
                    "--root",
                    root,
                    "scaffold",
                    "--apply",
                )
            invoke(
                root,
                skill / "scripts/agent_docs.py",
                "--root",
                root,
                "validate",
                "README.md",
                "--task",
                "test",
            )
        else:
            case = (
                "test_review_inbox.py"
                if name == "attended-review"
                else "test_experiment.py"
            )
            invoke(
                root, "-m", "unittest", "discover", "-s", skill / "tests", "-p", case
            )
        print("standalone", name, flush=True)
    root = base / "agent-docs"
    links = root / ".agents/skills"
    original = links / "agent-docs"
    before = original.resolve()
    user = root / ".mask/skill-config/implement-rfc/project.md"
    user.write_text("# Existing instructions\nPreserve my tracker.\n")
    policy = base / "routing.json"
    policy.write_text(
        json.dumps(
            dict(
                schema="spec-toolkit.v1",
                project="demo",
                actions={
                    "guidance": dict(
                        input=str(root / ".agent-docs.json"), versions=[1, 1]
                    ),
                    "review": dict(input=str(base / "wrong.json"), versions=[1, 1]),
                },
            )
        )
    )
    (base / "wrong.json").write_text('{"schema":"review.handback.v2"}')
    records = [
        policy,
        user,
        user.with_name("project.json"),
        root / "AGENTS.md",
        root / ".agent-docs.json",
    ]
    for n in ("adopted-plan", "pending-review", "claim"):
        path = root / n
        path.write_text("local " + n)
        records.append(path)
    saved = {path: path.read_bytes() for path in records}
    apply(root, "bundle", "install", BUNDLE)
    assert cli(root, "status", "--check")["healthy"]
    assert {p.name for p in links.iterdir()} == expected
    for action in ("author", "implement"):
        assert (
            "forwards-to: " + action + "-rfc"
            in (links / (action + "-spec") / "SKILL.md").read_text()
        )
    for action, code in [("guidance", 0), ("review", 2), ("history", 2)]:
        invoke(
            root,
            links / "implement-rfc/scripts/toolkit.py",
            "--repo-root",
            root,
            "--skills",
            links,
            "--policy",
            policy,
            "--action",
            action,
            code=code,
        )
    apply(root, "bundle", "uninstall", BUNDLE)
    assert original.resolve() == before and {p.name for p in links.iterdir()} == {
        "agent-docs"
    }
    assert all(p.read_bytes() == data for p, data in saved.items())
    invoke(
        root,
        original / "scripts/agent_docs.py",
        "--root",
        root,
        "validate",
        "README.md",
        "--task",
        "test",
    )
    assert cli(root, "status", "--check")["healthy"]
    print("composed and removed", revision, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mask-program", required=True, type=Path)
    parser.add_argument("--source-revision", default="HEAD")
    args = parser.parse_args()
    commit = git(SOURCE, "rev-parse", "--verify", args.source_revision + "^{commit}")
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUALIFICATION_TARGET_ROOT")
    ) as tmp:
        exercise(Path(tmp).resolve(), args.mask_program.resolve() / "mask.py", commit)
