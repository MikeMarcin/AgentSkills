import json
import subprocess
import sys
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/experiment.py"


class Trial(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "study"
        self.brief = dict(
            id="guide",
            workload="parser",
            dataset="10k",
            machine="fixture",
            build="release",
            metric="CPU",
            unit="ms",
            revision="base",
            procedure="warm up then five pairs",
            baseline=[40] * 5,
            target=32,
            direction="lower",
            tolerance=0,
            max_drift=0.05,
            memory_mib=64,
            max_minutes=90,
            attempts=3,
        )
        self.key = self.call("start", self.brief)["brief_sha256"]

    def call(self, action, data, code=0):
        src = self.base / "input.json"
        src.write_text(json.dumps(data))
        r = subprocess.run(
            [sys.executable, SCRIPT, self.root, action, src],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def trial(self, ms, mem, correct=True, control=40, code=0):
        return self.call(
            "trial",
            dict(
                brief_sha256=self.key,
                minutes=20,
                hypothesis="Reduce CPU",
                change="test patch",
                patch="fixture-" + str(ms),
                conditions=["parser", "10k", "fixture", "release"],
                samples=[ms] * 5,
                control=[control] * 5,
                memory_mib=mem,
                equal_output=correct,
                applicability="fixture only",
                retest="when dataset changes",
            ),
            code,
        )

    def test_budget(self):
        self.assertEqual(self.trial(26, 44, False)["decision"], "rejected")
        self.assertEqual(self.trial(30, 81)["decision"], "rejected")
        record = self.trial(34, 53)
        self.assertEqual(
            (record["decision"], record["stop"], record["effect"]),
            ("below target", "budget", -6),
        )
        self.trial(31, 50, code=1)

    def test_drift_and_target(self):
        self.assertIsNone(self.trial(24, 52, control=43)["effect"])
        self.assertEqual(self.trial(32, 60)["stop"], "target")
        self.trial(31, 60, code=1)

    def test_retrieval(self):
        self.trial(26, 44, False)
        self.trial(30, 53)

        def run(*args):
            return json.loads(
                subprocess.run(
                    [sys.executable, SCRIPT.with_name("results.py"), self.base, *args],
                    check=True,
                    capture_output=True,
                    text=True,
                    cwd=self.base,
                ).stdout
            )

        a, b = run("find", "parser")
        self.assertEqual(a["schema"], "improvement.result.v1")
        self.assertEqual((a["decision"], b["decision"]), ("rejected", "qualified"))
        self.assertTrue(
            all(x["landing"] is None and x["trial"]["retest"] for x in (a, b))
        )
        run("attach", b["measurement"], "landing", "fixture-ref")
        b["landing"] = "fixture-ref"
        self.assertEqual(run("find", "parser"), [a, b])
