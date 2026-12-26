"""Resolve the installed skill instructions and execute their portable public helpers."""

import json
import re
import subprocess
import sys
import unittest

from project_fixtures import git
import test_milestone_plan as fixtures


class Names(unittest.TestCase):
    setUp = fixtures.PlanTests.setUp
    write = fixtures.PlanTests.write
    save = fixtures.PlanTests.save

    def link(self, root, *names):
        for name in names:
            (root / ".agents/skills" / name).symlink_to(
                fixtures.SKILL.parent / name, target_is_directory=True
            )

    def resolve(self, root, name):
        path = root / ".agents/skills" / name
        text = (path / "SKILL.md").read_text()
        self.assertIn(f"name: {name}\n", text)
        forward = re.search(r"^  forwards-to: (\S+)$", text, re.M)
        if forward:
            self.assertIn("Resolve `" + forward[1] + "`", text)
            return self.resolve(root, forward[1])
        return path

    def run_helper(self, root, name, script, *args, code=0):
        r = subprocess.run(
            [
                sys.executable, "-B", self.resolve(root, name) / "scripts" / script,
                "--repo-root", root, *args, "--json",
            ],
            cwd=self.base,
            text=True,
            capture_output=True,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_forwarding_and_restart(self):
        for root in self.roots:
            self.link(root, "author-rfc", "implement-spec", "author-spec")

            for action in ("author", "implement"):
                self.assertEqual(
                    self.resolve(root, action + "-spec"), self.resolve(root, action + "-rfc")
                )

            def run(name, *args, **kwargs):
                return self.run_helper(root, name, "milestone_plan.py", *args, **kwargs)

            original, alias = "implement-rfc", "implement-spec"
            target = ("--target", "ONE-0001")
            for name in (original, alias):
                self.assertEqual(run(name, "discover", *target)["state"], "absent")
            legacy = root / "MILESTONES.md"
            legacy.write_text("Review first")
            for name in (alias, original):
                self.assertEqual(
                    run(name, "discover", *target)["state"], "needs-normalization"
                )
            legacy.unlink()
            run(original, "adopt", "--source-root", self.source, "--id-map", "map.json")
            binding = run(original, "bind", *target)
            self.assertEqual(run(alias, "bind", *target), binding)
            self.assertEqual(binding["obligations"][0]["source"], "ONE-0001")
            self.assertFalse(list((root / "docs/rfcs").glob("RFC-*.md")))
            path = root / binding["plan_path"]
            duplicate = path.parent.parent / "other/milestone-plan.json"
            self.write(duplicate, path.read_text())
            self.assertEqual(run(alias, "bind", *target, code=2)["state"], "ambiguous")
            duplicate.unlink()
            saved = path.read_bytes()
            path.write_text("{")
            self.assertEqual(run(alias, "bind", *target, code=2)["state"], "invalid")
            self.assertEqual(path.read_text(), "{")
            path.write_bytes(saved)
            (root / ".agents/skills" / alias).unlink()
            self.assertEqual(run(original, "bind", *target), binding)

    def test_one_issue_standalone_and_projected_closeout(self):
        standalone, linked = self.roots
        issue = "ONE-0001"
        relative_card = "docs/issues/20-ready/ONE-0001-demo.md"
        card = linked / relative_card
        card.write_text(card.read_text().replace("rfcs: []", 'rfcs: ["RFC-ONE-0001"]'))
        rfc = linked / "docs/rfcs/RFC-ONE-0001-demo.md"
        self.write(rfc, '---\nid: "RFC-ONE-0001"\nstatus: "Implementing"\n---\n')
        sibling = linked / "docs/issues/20-ready/ONE-0002-demo.md"
        self.write(sibling, card.read_text().replace(f'id: "{issue}"', 'id: "ONE-0002"'))
        self.plan["scope"]["rfcs"] = ["RFC-ONE-0001"]
        self.plan["scope"]["issues"].append("ONE-0002")
        self.plan["milestones"][0]["work"].append({"issue": "ONE-0002"})
        self.save(self.plan)

        for root in self.roots:
            self.link(root, "implement-issue")
            config = self.run_helper(root, "implement-issue", "project_config.py", "--compact")
            self.assertEqual(config["config"]["project"], root.name)
            rules = root / ".mask/skill-config/implement-rfc/project.json"
            facts = json.loads(rules.read_text())
            facts["bookkeeping"] = {
                "deferring_lanes": ["00-inbox", "10-backlog", "50-blocked"],
                "parked_on": ["human-review"], "blocked_by_forbidden_prefixes": [],
                "link_roots": ["docs"], "protected_globs": [], "editable_globs": [],
            }
            rules.write_text(json.dumps(facts))
            self.write(root / "docs/issues/NEXT_ID", "ONE-0003\n")

        def plan(root, *args, **kwargs):
            return self.run_helper(root, "implement-issue", "milestone_plan.py", *args, **kwargs)

        def board(root, *args, **kwargs):
            return self.run_helper(root, "implement-issue", "issue_board.py", *args, **kwargs)

        self.assertEqual(plan(standalone, "discover", "--target", issue)["state"], "absent")
        self.assertEqual(board(standalone, "inspect", issue)["fields"]["rfcs"], [])
        plan(linked, "adopt", "--source-root", self.source, "--id-map", "map.json")
        plan_path = linked / "docs/rfcs/plans/demo/milestone-plan.json"
        plan_bytes = plan_path.read_bytes()
        projection = "one-issue.json"
        self.write(linked / projection, json.dumps([{"issue": issue}]))
        inspect = ("inspect", "--target", issue, "--milestone", "usable", "--projection", projection)
        bound = plan(linked, *inspect)
        self.assertEqual(bound["work"], [{"issue": issue}])
        self.assertEqual([row["source"] for row in bound["obligations"]], [issue])
        self.assertEqual(bound["exit_criteria"][0]["text"], "Public path works")
        sibling_bytes, rfc_bytes = sibling.read_bytes(), rfc.read_bytes()

        plan_path.write_text("{")
        self.assertEqual(plan(linked, *inspect, code=2)["state"], "invalid")
        self.assertEqual(board(linked, "inspect", issue)["fields"]["status"], "Ready")
        plan_path.write_bytes(plan_bytes)
        git(linked, "add", "--", "docs", ".mask/skill-config/implement-rfc/project.json")
        git(linked, "commit", "-m", "Adopt sibling plan")
        board(linked, "claim", issue)
        resumed = plan(linked, *inspect)
        self.assertEqual(resumed["obligations"], bound["obligations"])
        self.assertEqual(resumed["planning"]["issues"][0]["status"], "In Progress")

        product = linked / "result.txt"
        product.write_text("expected issue result\n")
        git(linked, "add", "--", product.name)
        git(linked, "commit", "-m", "Implement selected issue")
        candidate = git(linked, "rev-parse", "HEAD")
        self.assertEqual(product.read_text().strip(), "expected issue result")
        receipt = self.base / "acceptance.json"
        record = {
            "criterion": "AC01", "revision": candidate, "outcome": "pass",
            "evidence": {"kind": "observation", "detail": "Observed exact fixture output."},
        }
        receipt.write_text(json.dumps({"approved": True, "decision": "done", "records": [record]}))
        finish = board(linked, "finish", issue, "--expect-revision", candidate, "--acceptance", receipt)
        self.assertEqual(finish["lane"], "60-done")
        self.assertEqual(board(linked, "inspect", issue)["fields"]["acceptance"], [record])
        self.assertEqual((sibling.read_bytes(), rfc.read_bytes(), plan_path.read_bytes()),
                         (sibling_bytes, rfc_bytes, plan_bytes))
        self.assertEqual(board(standalone, "inspect", issue)["fields"]["status"], "Ready")
        self.assertFalse(list((standalone / "docs/rfcs").glob("RFC-*.md")))
