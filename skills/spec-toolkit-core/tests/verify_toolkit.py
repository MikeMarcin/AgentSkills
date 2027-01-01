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
RETIRED = "agentskills/rfc"  # the bundle that projects switched from
CORE = "spec-toolkit-core"
COMMANDS = {"author-issue", "author-rfc", "author-spec", "implement-issue", "implement-rfc", "implement-spec"}
OTHERS = {"grill-rfc", "grill-me", "design-spec", "agent-docs", "attended-review", "improve",
          "cpp-contracts", "formal-verification"}
ALONE = [CORE, "author-issue", "author-rfc", "design-spec", "agent-docs", "attended-review",
         "improve", "formal-verification"]


def exercise(base, mask, revision, previous):
    upstream = base / "AgentSkills.git"
    git(base, "clone", "--bare", str(SOURCE), str(upstream))
    git(upstream, "update-ref", "refs/heads/main", previous)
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

    def check_installed(skill, *files):
        for relative in ("SKILL.md", *files):
            source = f"{revision}:skills/{skill.name}/{relative}"
            expected = subprocess.check_output(["git", "-C", upstream, "show", source])
            actual = (skill / relative).read_bytes()
            assert actual.replace(b"\r\n", b"\n") == expected.replace(b"\r\n", b"\n"), source

    def check_contracts(root, skill):
        check_installed(skill, "scripts/cpp_contracts.py", "scripts/lexer.py", "examples/quota.hpp")
        shown = invoke(root, skill / "scripts/cpp_contracts.py", "show", skill / "examples/quota.hpp")
        assert "pre(capacity >= 0)" in shown and "//%" not in shown

    def check_browsing(root, skill):
        script = skill / "scripts/agent_docs.py"
        check_installed(skill, "scripts/agent_docs.py")
        args = (script, "--root", root, "specs")
        registry = root / ".agent-docs.json"
        contract = root / "retry.md"
        contract.write_text(f"# Retry\nThe limit in {root.name} is three.\n")
        registry.write_text(json.dumps({
            "schema": "agent-docs.v1",
            "sources": [{"kind": "contract", "status": "current", "path": "retry.md"}],
        }))
        before = (registry.read_bytes(), contract.read_bytes())
        listed, = json.loads(invoke(root, *args))["specs"]
        found, = json.loads(invoke(root, *args, "--search", "three"))["specs"]
        opened, = json.loads(invoke(root, *args, "--show", listed["path"]))["specs"]
        assert listed["path"] == found["path"] == "retry.md" and found["line"] == 2
        assert opened["text"] == contract.read_text() and root.name in opened["text"]
        assert before == (registry.read_bytes(), contract.read_bytes())

    def check_issue(root, tools, active):
        """One live issue works from the shared scripts alone."""
        check_installed(tools, "references/work.md", "references/specs.md", "references/drafting.md")
        snapshot = active.read_bytes()
        args = ("--repo-root", root)
        selected = json.loads(invoke(root, tools / "scripts/issue_board.py", *args, "inspect", "APP-0001", "--json"))
        assert root / selected["path"] == active
        assert selected["fields"]["id"] == "APP-0001" and selected["fields"]["status"] == "In Progress"
        discovered = invoke(root, tools / "scripts/milestone_plan.py", *args, "discover", "--target", "APP-0001", "--json")
        assert json.loads(discovered)["state"] == "absent"
        invoke(root, tools / "scripts/issue_board.py", *args, "validate", "--json")
        assert active.read_bytes() == snapshot

    def apply(root, *args, removed=None):
        args = (*args, "--offline")
        preview = cli(root, *args, "--dry-run")
        assert preview["plan_hash"]
        if removed is not None:
            assert set(preview["removed"]) == {"agentskills/" + name for name in removed}, preview
        for action in preview.get("setup", {}).get("actions", []):
            assert CORE in json.dumps(action) or "implement-rfc" in json.dumps(action), action
        return cli(root, *args, "--approve-plan", preview["plan_hash"])

    cli(base, "capabilities")
    cli(base, "tap", "agentskills", str(upstream), "--ref", "refs/heads/main")
    # Allow the local Git transfer to finish under load within the CLI deadline.
    cli(base, "config", "set", "--git-timeout", "90")
    cli(base, "tap", "fetch", "agentskills")

    def project(name):
        """A project with its own rules, role limits and one claimed card."""
        root = base / name
        facts = init_repo(root, token=name)
        facts["role_addenda"]["rfc-worker"] = ["Retain the migration fixture constraint."]
        config = root / ".mask/skill-config/implement-rfc"
        (config / "project.json").write_text(json.dumps(facts))
        active = root / "docs/issues/30-in-progress/APP-0001-example.md"
        active.parent.mkdir(parents=True)
        active.write_text(
            '---\nschema: "implement-rfc.card.v1"\nid: "APP-0001"\nstatus: "In Progress"\n'
            'title: "Check links"\nrfcs: []\ndepends_on: []\n---\n\nCheck links.\n'
        )
        (root / "docs/issues/NEXT_ID").write_text("APP-0002\n")
        kept = (active, root / "docs/issues/NEXT_ID", config / "project.json", config / "project.md")
        return root, active, {path: path.read_bytes() for path in kept}

    def check_toolkit(root, active, saved):
        """Everything is installed, shared parts only once, and the project's own files are untouched."""
        links = root / ".agents/skills"
        assert cli(root, "status", "--check")["healthy"]
        assert {p.name for p in links.iterdir()} == expected
        for name in expected:
            assert (links / name).is_symlink()
            check_installed(links / name)
        assert not (links / "implement-rfc/scripts").exists()
        assert all(p.read_bytes() == data for p, data in saved.items())
        roles = json.loads((links / CORE / "config/roles.json").read_text())["roles"]
        assert len(roles) == 9 and all(name.startswith("sdd-") for name in roles)
        for directory, suffix in ((".codex/agents", ".toml"), (".claude/agents", ".md"), (".agents/agents", ".md")):
            agents = root / directory
            assert {p.stem for p in agents.glob("*" + suffix)} == set(roles), list(agents.iterdir())
            for name in ("sdd-worker", "sdd-worker-deep"):
                assert (agents / (name + suffix)).read_text().count("Retain the migration fixture constraint.") == 1
        check_issue(root, links / CORE, active)
        check_browsing(root, links / "agent-docs")
        check_contracts(root, links / "cpp-contracts")
        check_installed(links / "formal-verification", "LICENSE")

    def members(bundle):
        return {row["id"] for row in cli(base, "bundle", "show", bundle)["bundle"]["bindings"]}

    expected = {CORE} | COMMANDS | OTHERS
    if previous != revision:
        # One project on each bundle that an earlier version offered.
        started, before = {}, {}
        catalog = json.loads(git(upstream, "show", revision + ":mask-source.json"))["packages"]
        for name, bundle in (("toolkit", BUNDLE), ("rfc", RETIRED)):
            started[name] = project(name)
            apply(started[name][0], "bundle", "install", bundle)
            assert cli(started[name][0], "status", "--check")["healthy"]
            before[name] = members(bundle)
        git(upstream, "update-ref", "refs/heads/main", revision, previous)
        cli(base, "tap", "fetch", "agentskills")
        root = started["toolkit"][0]
        apply(root, "bundle", "upgrade", BUNDLE, removed=before["toolkit"] - catalog.keys())
        check_toolkit(*started["toolkit"])
        print("upgraded toolkit", previous, "to", revision, flush=True)
        root = started["rfc"][0]
        # The old workflow and the new shared skill set up the same roles, so the old one goes first.
        apply(root, "bundle", "uninstall", RETIRED, removed=before["rfc"])
        apply(root, "bundle", "install", BUNDLE, removed=())
        check_toolkit(*started["rfc"])
        print("switched from the retired bundle", previous, "to", revision, flush=True)

    assert cli(base, "bundle", "show", BUNDLE)["bundle"]["commit"] == revision
    assert members(BUNDLE) == expected
    fresh = project("fresh")
    apply(fresh[0], "bundle", "install", BUNDLE)
    check_toolkit(*fresh)
    print("installed", sorted(expected), flush=True)

    for name in ALONE:
        root = base / name
        if name in ("design-spec", "formal-verification"):
            root.mkdir()
            git(root, "init", "-b", "main")
        else:
            init_repo(root, token="demo")
        cli(root, "list")
        apply(root, "install", "agentskills/" + name)
        links = root / ".agents/skills"
        assert {p.name for p in links.iterdir()} == {name}
        skill = links / name
        assert skill.is_symlink()
        if name == "author-issue":
            check_installed(skill)
            apply(root, "install", "agentskills/" + CORE, removed=())
            invoke(root, links / CORE / "scripts/draft_issue.py", "draft.md",
                   "--title", "Fix help", "--scope", "Link", "--check", "Open")
            assert "rfcs: []" in (root / "draft.md").read_text()
        elif name == "author-rfc":
            check_installed(skill, "assets/rfc.template.md", "references/artifact-contract.md")
        elif name == "design-spec":
            check_installed(skill)
            assert cli(root, "status", "--check")["healthy"]
            original = skill.resolve()
            apply(root, "install", "agentskills/author-spec", "agentskills/author-rfc", removed=())
            assert {p.name for p in links.iterdir()} == {name, "author-spec", "author-rfc"}
            assert skill.resolve() == original
            for companion in ("author-spec", "author-rfc"):
                check_installed(links / companion)
            assert cli(root, "status", "--check")["healthy"]
            assert not (root / ".agent-docs.json").exists()
            assert not (root / ".mask/skill-config").exists()
        elif name == "formal-verification":
            check_installed(skill, "LICENSE")
            assert cli(root, "status", "--check")["healthy"]
            assert not (root / ".mask/skill-config").exists()
        elif name == CORE:
            invoke(
                root,
                skill / "scripts/project_config.py",
                "--repo-root",
                root,
                "--compact",
            )
            invoke(root, skill / "scripts/shared_board.py", "--help")
        elif name == "agent-docs":
            check_installed(skill, "references/setup.md", "references/curator.md")
            for _ in range(2):
                invoke(
                    root,
                    skill / "scripts/agent_docs.py",
                    "--root",
                    root,
                    "scaffold",
                    "--apply",
                )
            check_browsing(root, skill)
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
            if name == "improve":
                check_installed(skill, "references/experiments.md")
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
    for action, code in [("guidance", 0), ("review", 2), ("history", 2)]:
        invoke(
            root,
            links / CORE / "scripts/toolkit.py",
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
    parser.add_argument(
        "--upgrade-from", metavar="COMMIT",
        help="Also upgrade and switch projects that were installed from this older commit",
    )
    args = parser.parse_args()
    commit = git(SOURCE, "rev-parse", "--verify", args.source_revision + "^{commit}")
    previous = git(SOURCE, "rev-parse", "--verify", args.upgrade_from + "^{commit}") if args.upgrade_from else commit
    with tempfile.TemporaryDirectory(dir=os.environ.get("QUALIFICATION_TARGET_ROOT")) as tmp:
        exercise(Path(tmp).resolve(), args.mask_program.resolve() / "mask.py", commit, previous)
