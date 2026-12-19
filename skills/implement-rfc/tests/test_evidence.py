"""Synthetic wiring exercise. Human acceptance uses the separate offline packet."""

import json
import tempfile
from pathlib import Path
import unittest
import os
import local_pilot
from project_fixtures import git


@unittest.skipUnless(os.name == "posix", "Unix pilot")
class Evidence(unittest.TestCase):
    def test_gates(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = local_pilot.Pilot()
            p.base = Path(tmp).resolve()
            try:
                status = p.prepare_pilot()
                self.gates(p, status)
            finally:
                p.doCleanups()

    def gates(self, p, status):
        def answer(outcome):
            card = next(c for c in status["candidates"] if c["id"] == "recovery")
            payload = dict(
                schema_version=1,
                session=status["session"],
                decisions=[
                    dict(
                        candidate="recovery",
                        fingerprint=card["fingerprint"],
                        decision_id=outcome,
                        outcome=outcome,
                    )
                ],
            )
            path = p.base / "synthetic.json"
            path.write_text(json.dumps(payload))
            p.review("import", "--file", path)
            p.review("hand-back")
            p.consume(outcome)

        def step(action, key, cid, actor="a", **kw):
            snap = p.base / (key + "-read")
            p.call(actor, "read", snapshot=snap)
            return p.call(
                actor, action, key, snapshot=snap, id="APP-000" + cid, root=p.a, **kw
            )

        step("claim", "premature", "1", fail=True)
        answer("accept")
        step("claim", "ok", "1")
        step("claim", "unlanded", "2", fail=True)
        owner = json.loads((p.base / "after").read_bytes())["current"]["items"][
            "APP-0003"
        ]["owner"]
        step("finish", "accepted-work", "3", owner, evidence="Completed review task")
        answer("withdrawn")
        step("finish", "revoked", "1", evidence="check", fail=True)
        (p.a / "guide.md").write_text(local_pilot.TEXT)
        git(p.a, "add", "guide.md")
        git(p.a, "commit", "-m", "Integrate exact document")
        step(
            "landing",
            "proof",
            "3",
            "audit",
            reason="Checked the resulting commit",
            path="guide.md",
            commit=git(p.a, "rev-parse", "HEAD"),
            ref="refs/heads/main",
            evidence="Matched guide bytes",
        )
        step("claim", "landed", "2")
        step("finish", "still-revoked", "1", evidence="check", fail=True)
