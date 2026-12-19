import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CLI = Path(__file__).resolve().parents[1] / "scripts/curator.py"


class Curation(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.inputs = [
            dict(
                id="old@1",
                path="negative.md",
                status="historical",
                scope="desktop",
                conditions="no plugin",
                retest="plugin added",
            ),
            dict(id="source@2", path="feature.txt", scope="desktop", status="current"),
        ]
        self.policy = self.root / ".curator.json"
        self.write()
        (self.root / "negative.md").write_text("No backend on desktop.")
        (self.root / "feature.txt").write_text("Optional backend, default off.")
        (self.root / "guide.md").write_text(
            "No backend on desktop.\nOld rule still applies.\n"
        )

    def write(self, **extra):
        self.policy.write_text(
            json.dumps(
                dict(schema="agent-docs.curator.v1", inputs=self.inputs, **extra)
            )
        )

    def call(self, *args, code=0):
        r = subprocess.run(
            [sys.executable, CLI, "--root", self.root, *args],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def test_projection(self):
        result = self.call()
        self.assertEqual(result, self.call())
        self.inputs.append(
            dict(
                id="decision@2",
                path="export.json",
                reader="handback",
                candidate="guide",
            )
        )
        self.write()
        data = json.dumps(
            dict(
                id="session",
                schema_version=3,
                sequence=9,
                handed_back="then",
                candidates=dict(
                    guide=dict(
                        revision="two", fingerprint="id", document="new", decision=None
                    )
                ),
            )
        )
        path = self.root / "export.json"
        path.write_text(data)
        before = {p: p.read_bytes() for p in self.root.iterdir()}
        report = self.call()
        self.assertEqual(report["old@1"], result["old@1"])
        self.assertIsNone(report["decision@2"]["content"]["decision"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.iterdir()})

    def test_replacement(self):
        change = dict(
            old="old@1",
            new="source@2",
            scope="desktop",
            guide="guide.md",
            before="No backend on desktop.",
            after="Optional backend, default off.",
            reason="Backend introduced",
            revision="v2",
            impact="setup",
            conditions="optional plugin",
        )
        self.write(changes=[change])
        proposal = self.call("--propose")
        self.assertEqual(proposal, self.call("--propose"))
        approved = self.root / "review.json"
        approved.write_text(json.dumps(proposal))
        self.write(changes=[change, dict(change, old="source@2", new="old@1")])
        self.assertIn("cycle", self.call("--propose", code=1)["error"])
        self.write(changes=[dict(change, scope="all")])
        self.assertEqual(self.call("--propose")[0]["action"], "resolve-conflict")
        self.write(changes=[change])
        evidence = self.root / "feature.txt"
        before = evidence.read_bytes()
        evidence.write_bytes(before + b" drift")
        self.call("--apply-reviewed", approved, code=1)
        evidence.write_bytes(before)
        self.call("--apply-reviewed", approved)
        self.assertEqual(self.call("--propose"), [])
        self.assertIn("Old rule still applies.", (self.root / "guide.md").read_text())
        self.assertEqual((self.root / "negative.md").read_text(), change["before"])
