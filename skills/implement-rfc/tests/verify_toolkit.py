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
RFC = "agentskills/rfc"
CORES = [
    "author-issue",
    "author-rfc",
    "design-spec",
    "implement-rfc",
    "agent-docs",
    "attended-review",
    "improve",
    "formal-verification",
]


def exercise(base, mask, revision, rfc_revision, upgrade_toolkit):
    upstream = base / "AgentSkills.git"
    git(base, "clone", "--bare", str(SOURCE), str(upstream))
    git(upstream, "update-ref", "refs/heads/main", rfc_revision)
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

    def check_issue(root, skill, active):
        check_installed(skill)
        companion, = [
            line.split(": ", 1)[1] for line in (skill / "SKILL.md").read_text().splitlines()
            if line.startswith("  forwards-to: ")
        ]
        assert companion == "implement-rfc"
        scripts = skill.parent / companion / "scripts"
        snapshot = active.read_bytes()
        args = ("--repo-root", root)
        selected = json.loads(invoke(root, scripts / "issue_board.py", *args, "inspect", "APP-0001", "--json"))
        assert root / selected["path"] == active
        assert selected["fields"]["id"] == "APP-0001" and selected["fields"]["status"] == "In Progress"
        discovered = invoke(root, scripts / "milestone_plan.py", *args, "discover", "--target", "APP-0001", "--json")
        assert json.loads(discovered)["state"] == "absent"
        assert active.read_bytes() == snapshot

    def apply(root, *args, removed=None):
        args = (*args, "--offline")
        preview = cli(root, *args, "--dry-run")
        assert preview["plan_hash"]
        if removed is not None:
            assert set(preview["removed"]) == {"agentskills/" + name for name in removed}, preview
        for action in preview.get("setup", {}).get("actions", []):
            assert "implement-rfc" in json.dumps(action), action
        return cli(root, *args, "--approve-plan", preview["plan_hash"])

    cli(base, "capabilities")
    cli(base, "tap", "agentskills", str(upstream), "--ref", "refs/heads/main")
    # Allow the local Git transfer to finish under load within the CLI deadline.
    cli(base, "config", "set", "--git-timeout", "90")
    cli(base, "tap", "fetch", "agentskills")

    if upgrade_toolkit:
        previous_toolkit = base / "previous-toolkit"
        init_repo(previous_toolkit, token="previous")
        previous_bindings = {b["id"] for b in cli(previous_toolkit, "bundle", "show", BUNDLE)["bundle"]["bindings"]}
        apply(previous_toolkit, "bundle", "install", BUNDLE)
        previous_engine = base / "previous-engine"
        init_repo(previous_engine, token="engine")
        apply(previous_engine, "install", "agentskills/implement-rfc")
        engine_links = previous_engine / ".agents/skills"
        old_engine = (engine_links / "implement-rfc").resolve()

    # Start with only the RFC bundle so manual selections cannot hide a lost skill.
    root = base / "migration"
    project = init_repo(root, token="migration")
    project["role_addenda"]["rfc-worker"] = ["Retain the migration fixture constraint."]
    (root / ".mask/skill-config/implement-rfc/project.json").write_text(json.dumps(project))
    links = root / ".agents/skills"
    old = cli(root, "bundle", "show", RFC)["bundle"]
    assert old["commit"] == rfc_revision
    cli(root, "list")
    apply(root, "bundle", "install", RFC)
    assert cli(root, "status", "--check")["healthy"]
    assert {p.name for p in links.iterdir()} == {b["id"] for b in old["bindings"]}
    board = root / "docs/issues"
    active = board / "30-in-progress/APP-0001-example.md"
    active.parent.mkdir(parents=True)
    active.write_text(
        '---\nschema: "implement-rfc.card.v1"\nid: "APP-0001"\nstatus: "In Progress"\n'
        'title: "Check links"\nrfcs: []\ndepends_on: []\n---\n\nCheck links.\n'
    )
    (board / "NEXT_ID").write_text("APP-0002\n")
    config = root / ".mask/skill-config/implement-rfc"
    saved = {
        path: path.read_bytes()
        for path in (
            active,
            board / "NEXT_ID",
            config / "project.json",
            config / "project.md",
        )
    }
    if rfc_revision != revision:
        git(upstream, "update-ref", "refs/heads/main", revision, rfc_revision)
        cli(base, "tap", "fetch", "agentskills")
    bundle = cli(base, "bundle", "show", BUNDLE)["bundle"]
    assert bundle["commit"] == revision
    rfc = cli(base, "bundle", "show", RFC)["bundle"]
    rfc_bindings = {b["id"] for b in rfc["bindings"]}
    assert rfc_bindings == {"author-rfc", "grill-rfc", "grill-me", "implement-rfc"}
    old_bindings = {b["id"] for b in old["bindings"]}
    catalog = json.loads(git(upstream, "show", revision + ":mask-source.json"))["packages"]
    retired = old_bindings - catalog.keys()
    assert old_bindings == rfc_bindings | retired
    if rfc_revision != revision:
        apply(root, "bundle", "upgrade", RFC, removed=retired)
        assert {p.name for p in links.iterdir()} == rfc_bindings
        assert cli(root, "status", "--check")["healthy"]
        # The smaller bundle must keep working without the toolkit's optional companions.
        engine = links / "implement-rfc"
        check_installed(engine, "references/verification-and-closeout.md")
        invoke(root, engine / "scripts/project_config.py", "--repo-root", root, "--compact")
        invoke(root, engine / "scripts/execution_strategy.py", "resolve", "--json")
    expected = rfc_bindings | set(CORES + ["author-spec", "implement-spec", "implement-issue", "cpp-contracts"])
    assert {b["id"] for b in bundle["bindings"]} == expected
    assert len(bundle["bindings"]) == len(expected)

    if upgrade_toolkit:
        added = expected - previous_bindings
        assert added <= {"implement-issue", "design-spec", "cpp-contracts", "formal-verification"}
        assert previous_bindings - expected == retired
        apply(previous_toolkit, "bundle", "upgrade", BUNDLE, removed=retired)
        toolkit_links = previous_toolkit / ".agents/skills"
        assert cli(previous_toolkit, "status", "--check")["healthy"]
        assert {p.name for p in toolkit_links.iterdir()} == expected
        check_installed(toolkit_links / "implement-issue")
        check_installed(toolkit_links / "design-spec")
        check_contracts(previous_toolkit, toolkit_links / "cpp-contracts")
        check_installed(toolkit_links / "formal-verification", "LICENSE")
        print("upgraded previous toolkit", rfc_revision, "to", revision, "added", sorted(added), flush=True)

        # Add just the entry point alongside the older installed workflow.
        old_card = previous_engine / active.relative_to(root)
        old_card.parent.mkdir(parents=True)
        old_card.write_bytes(active.read_bytes())
        (old_card.parent.parent / "NEXT_ID").write_bytes((board / "NEXT_ID").read_bytes())
        apply(previous_engine, "install", "agentskills/implement-issue", removed=())
        assert (engine_links / "implement-rfc").resolve() == old_engine
        check_issue(previous_engine, engine_links / "implement-issue", old_card)
        print("composed implement-issue with previous engine", rfc_revision, flush=True)

    apply(root, "bundle", "install", BUNDLE, removed=())
    if rfc_revision != revision:
        apply(root, "bundle", "upgrade", BUNDLE, removed=())
    apply(root, "bundle", "uninstall", RFC, removed=())
    assert cli(root, "status", "--check")["healthy"]
    assert {p.name for p in links.iterdir()} == expected
    for name in expected:
        assert (links / name).is_symlink()
        check_installed(links / name)
    assert all(p.read_bytes() == data for p, data in saved.items())
    roles = json.loads((links / "implement-rfc/config/roles.json").read_text())["roles"]
    assert len(roles) == 9 and all(name.startswith("sdd-") for name in roles)
    for directory, suffix in ((".codex/agents", ".toml"), (".claude/agents", ".md"), (".agents/agents", ".md")):
        agents = root / directory
        assert {p.stem for p in agents.glob("*" + suffix)} == set(roles), list(agents.iterdir())
        for name in ("sdd-worker", "sdd-worker-deep"):
            assert (agents / (name + suffix)).read_text().count("Retain the migration fixture constraint.") == 1
    check_browsing(root, links / "agent-docs")
    check_contracts(root, links / "cpp-contracts")
    check_issue(root, links / "implement-issue", active)
    assert (links / "implement-rfc/scripts/toolkit.py").is_file()
    invoke(
        root,
        links / "implement-rfc/scripts/issue_board.py",
        "--repo-root",
        root,
        "validate",
        "--json",
    )
    print("migrated RFC bundle", sorted(expected), "retired", sorted(retired), flush=True)

    issue_root = base / "implement-issue"
    init_repo(issue_root, token="issue")
    apply(issue_root, "install", "agentskills/implement-issue")
    issue_links = issue_root / ".agents/skills"
    assert {p.name for p in issue_links.iterdir()} == {"implement-issue"}
    assert (issue_links / "implement-issue").is_symlink()
    check_installed(issue_links / "implement-issue")
    print("standalone implement-issue", flush=True)

    for name in CORES:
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
    parser.add_argument(
        "--rfc-revision", help="Start with the RFC bundle from an older source commit"
    )
    parser.add_argument(
        "--upgrade-toolkit", action="store_true",
        help="Also verify migration from the previous toolkit at --rfc-revision",
    )
    args = parser.parse_args()
    commit = git(SOURCE, "rev-parse", "--verify", args.source_revision + "^{commit}")
    previous = (
        git(SOURCE, "rev-parse", "--verify", args.rfc_revision + "^{commit}")
        if args.rfc_revision
        else commit
    )
    if args.upgrade_toolkit and previous == commit:
        parser.error("--upgrade-toolkit requires an earlier --rfc-revision")
    with tempfile.TemporaryDirectory(
        dir=os.environ.get("QUALIFICATION_TARGET_ROOT")
    ) as tmp:
        exercise(
            Path(tmp).resolve(),
            args.mask_program.resolve() / "mask.py",
            commit,
            previous,
            args.upgrade_toolkit,
        )
