"""Public compatibility preview, with no automatic discovery or live writes."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from project_fixtures import init_repo

SKILLS = Path(__file__).resolve().parents[2]


class Preview(unittest.TestCase):
    def test_scope_and_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            init_repo(root)
            links = root / ".agents/skills"
            links.mkdir(parents=True)
            for name in ("spec-toolkit-core", "agent-docs", "improve"):
                (links / name).symlink_to(SKILLS / name, target_is_directory=True)
            path = root / "policy.json"
            guidance = root / "rules.json"
            guidance.write_text('{"schema":"agent-docs.v1","sources":[]}')
            review = root / "receipt.json"
            review.write_text('{"schema":"review.handback.v2"}')
            trial = root / "trial-0001.json"
            trial.write_text('{"schema":"improvement.result.v1"}')
            settings = dict(
                schema="spec-toolkit.v1",
                project="fixture",
                actions={
                    k: dict(input=str(v), versions=[1, 1])
                    for k, v in [
                        ("review", review),
                        ("guidance", guidance),
                        ("measurement", trial),
                    ]
                },
            )

            def run(*args, code=0):
                path.write_text(json.dumps(settings))
                r = subprocess.run(
                    [
                        sys.executable,
                        links / "spec-toolkit-core/scripts/toolkit.py",
                        "--repo-root",
                        root,
                        "--policy",
                        path,
                        "--skills",
                        links,
                        *args,
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(r.returncode, code, r.stderr + r.stdout)
                self.assertEqual(json.loads(path.read_text()), settings)
                return json.loads(r.stdout)

            self.assertEqual(run()["actions"]["review"]["state"], "unavailable")
            run("--action", "review", code=2)
            run("--action", "coordination", code=2)
            (links / "attended-review").symlink_to(
                SKILLS / "attended-review", target_is_directory=True
            )
            self.assertIn(
                "incompatible record",
                run("--action", "review", code=2)["actions"]["review"]["error"],
            )
            run("--action", "guidance")
            result = run("--action", "measurement")["actions"]["measurement"]
            self.assertEqual(result["reader"], "improve")
            self.assertEqual(result["schema"], "improvement.result.v1")
            trial.write_text('{"schema":"improve.result.v1"}')
            run("--action", "measurement", code=2)
            review.write_text(
                '{"schema":"review.handback.v1","scope":{"project":"other"}}'
            )
            run("--action", "review", code=2)
            review.write_text(
                '{"schema":"review.handback.v1","scope":{"project":"fixture"}}'
            )
            self.assertFalse(run("--action", "review")["evidence_verified"])
            settings["actions"]["review"]["versions"] = [2, 3]
            run("--action", "review", code=2)
            settings["project"] = "other"
            run(code=2)
