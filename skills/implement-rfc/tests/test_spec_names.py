"""Resolve the installed skill instructions and execute their portable public helpers."""

import json
import re
import subprocess
import sys
import unittest

import test_milestone_plan as fixtures


class Names(unittest.TestCase):
    setUp = fixtures.PlanTests.setUp
    write = fixtures.PlanTests.write
    save = fixtures.PlanTests.save

    def test_forwarding_and_restart(self):
        for root in self.roots:
            skills = root / ".agents/skills"
            for name in ("author-rfc", "implement-spec", "author-spec"):
                (skills / name).symlink_to(
                    fixtures.SKILL.parent / name, target_is_directory=True
                )

            def resolve(name):
                path = skills / name
                text = (path / "SKILL.md").read_text()
                self.assertIn(f"name: {name}\n", text)
                forward = re.search(r"^  forwards-to: (\S+)$", text, re.M)
                if forward:
                    self.assertIn("Resolve `" + forward[1] + "`", text)
                    return resolve(forward[1])
                return path

            for action in ("author", "implement"):
                self.assertEqual(resolve(action + "-spec"), resolve(action + "-rfc"))

            def run(name, *args, code=0):
                r = subprocess.run(
                    [
                        sys.executable,
                        resolve(name) / "scripts/milestone_plan.py",
                        "--repo-root",
                        root,
                        "--json",
                        *args,
                    ],
                    cwd=self.base,
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                return json.loads(r.stdout)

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
            (skills / alias).unlink()
            self.assertEqual(run(original, "bind", *target), binding)
