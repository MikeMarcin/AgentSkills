"""An independent filing does not extend the in-progress mandate."""

import json
import subprocess
import sys
import unittest

from project_fixtures import git
import test_milestone_plan as fixtures


class Followup(unittest.TestCase):
    setUp = fixtures.PlanTests.setUp
    write = fixtures.PlanTests.write
    save = fixtures.PlanTests.save
    cli = fixtures.PlanTests.cli
    adopt = fixtures.PlanTests.adopt

    def test_origin_is_not_a_dependency(self):
        root = self.roots[0]
        policy = root / ".mask/skill-config/implement-rfc/project.json"
        config = json.loads(policy.read_bytes())
        config["bookkeeping"] = fixtures.mp.board_model.policy(config)
        config["bookkeeping"]["link_roots"] = ["docs/issues", "docs/rfcs"]
        policy.write_text(json.dumps(config))
        self.write(root / "docs/issues/NEXT_ID", "ONE-0002\n")
        self.adopt(root)
        git(root, "add", "docs")
        git(root, "commit", "-m", "Adopt group")
        scripts = root / ".agents/skills/spec-toolkit-core/scripts"

        def call(script, *args):
            r = subprocess.run(
                [sys.executable, scripts / script, "--repo-root", root, *args],
                text=True,
                capture_output=True,
            )
            self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
            return json.loads(r.stdout)

        call(
            "issue_board.py",
            "claim",
            "ONE-0001",
            "--json",
            "--expect-revision",
            git(root, "rev-parse", "HEAD"),
        )

        def binding():
            return self.cli(root, "bind", "--target", "ONE-0001")

        initial = binding()
        draft = self.base / "followup.md"
        subprocess.run(
            [
                sys.executable,
                fixtures.SKILL.parent / "spec-toolkit-core/scripts/draft_issue.py",
                draft,
                "--origin",
                "ONE-0001 check-log",
                "--title",
                "Fix help link",
                "--scope",
                "Broken link seen during check",
                "--check",
                "Open help",
            ],
            check=True,
            capture_output=True,
        )
        reservation = call("file_issue.py", draft, "--apply")
        git(root, "add", "--", *reservation["paths"])
        git(root, "commit", "-m", "Reserve independently")
        new = call("file_issue.py", draft, "--apply")
        self.assertEqual(new["id"], "ONE-0002")
        card = call("issue_board.py", "inspect", new["id"], "--json")
        self.assertEqual(card["fields"]["metadata"]["origin"], "ONE-0001 check-log")
        self.assertEqual(card["fields"]["depends_on"], [])
        self.assertEqual(initial, binding())
        self.assertEqual(
            call("issue_board.py", "inspect", "ONE-0001", "--json")["fields"]["status"],
            "In Progress",
        )
