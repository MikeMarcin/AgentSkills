"""Offline producer integration, synthetic responses only."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from attended_review import ReviewError, open_session
import review_inbox as inbox


def candidate(name, document, base="1" * 40):
    return dict(
        kind="decision",
        id=name,
        title="Keep the explicit retry?",
        revision=hashlib.sha256(document.encode()).hexdigest(),
        why="Until decided, the guide cannot recommend a recovery step.",
        criteria=["The reader can identify who owns the work."],
        paths=[name + ".md"],
        note="Recommend checking the current owner. The alternative is to wait for the coordinator.",
        document=document,
        metadata=dict(
            state="working",
            base=base,
            material_sha256=hashlib.sha256(document.encode()).hexdigest(),
        ),
    )


class Inbox(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.state = self.root / "state"
        self.box = self.root / "inbox"
        self.source = self.root / "source"
        self.registry = self.root / "registry"
        for path in (self.box, self.state, self.source, self.registry):
            path.mkdir(mode=0o700)
        self.s = open_session(self.source, self.registry, self.state, initialize=True)
        self.s.initialize(
            dict(
                schema_version=3,
                candidates=[
                    candidate("retry", "Check current ownership after a lost reply."),
                    candidate("other", "Keep notes?"),
                ],
            )
        )
        self.s.prepare()
        self.scope = dict(
            project="demo",
            review="guide",
            recipient="owner",
            origin="local",
            session=self.s.status()["session"],
        )
        for path in (self.box, self.state):
            (path / "route.json").write_text(json.dumps(self.scope))

    def verdict(self, outcome="accept", key="decision", fp=None):
        card = next(c for c in self.s.status()["candidates"] if c["id"] == "retry")
        return self.s.intake(
            dict(
                schema_version=1,
                session=self.scope["session"],
                decisions=[
                    dict(
                        candidate="retry",
                        fingerprint=fp or card["fingerprint"],
                        decision_id=key,
                        outcome=outcome,
                    )
                ],
            )
        )

    def test_notifications(self):
        with self.assertRaises(ValueError):
            inbox.notify(self.s, self.root / "missing", self.scope, ["retry"])
        self.assertEqual(len(list(self.state.glob("request-*.json"))), 1)
        for _ in range(2):
            inbox.notify(self.s, self.box, self.scope, ["retry"])
        self.assertEqual(len(list(self.box.glob("request-*.json"))), 1)
        self.verdict()
        self.verdict()
        with self.assertRaises(ReviewError):
            self.verdict("reject")
        with self.assertRaises(ReviewError):
            self.verdict(fp="wrong")
        self.verdict("reject", "correction")
        self.s.pause()
        self.s.resume_development(selected=["retry"])
        self.s.initialize(
            dict(schema_version=3, candidates=[candidate("retry", "Use a new check.")])
        )
        self.s.prepare()
        inbox.notify(self.s, self.box, self.scope, ["retry"])
        self.assertEqual(len(list(self.box.glob("request-*.json"))), 2)
        self.assertTrue(all(not c["decision"] for c in self.s.status()["candidates"]))

    def test_handback(self):
        from unittest.mock import patch

        self.verdict()
        self.s.hand_back()
        out = inbox.freeze(self.s, self.scope)
        original = inbox.store

        def interrupted(path, data):
            if path.suffix == ".ack":
                raise OSError("lost reply")
            original(path, data)

        with patch.object(inbox, "store", interrupted), self.assertRaises(OSError):
            inbox.deliver(out, self.box, self.scope)
        self.assertFalse(out.with_suffix(".ack").exists())
        receipt = inbox.deliver(out, self.box, self.scope)
        self.assertEqual(receipt, inbox.deliver(out, self.box, self.scope))
        self.assertEqual(len(list(self.box.glob("*.archive"))), 1)
        self.verdict("withdrawn", "new")
        self.s.hand_back()
        second = inbox.freeze(self.s, self.scope)
        inbox.deliver(second, self.box, self.scope)
        results = inbox.search(self.box, "demo", "owner", "lost reply")
        self.assertEqual([x["outcome"] for x in results], ["accept", "pending"])
        self.assertEqual([x["latest_snapshot"] for x in results], [False, True])
        self.assertEqual(results[0]["landing"], "unknown")
        with self.assertRaises(ValueError):
            inbox.search(self.box, "another", "owner", "")
        with self.assertRaises(ValueError):
            inbox.search(self.box, "demo", "visitor", "")
        target = self.box / second.name
        target.write_bytes(b"conflict")
        with self.assertRaises(ValueError):
            inbox.deliver(second, self.box, self.scope)
        self.assertEqual(target.read_bytes(), b"conflict")

    def test_replacement_does_not_inherit_approval(self):
        self.verdict()
        self.s.hand_back()
        out = inbox.freeze(self.s, self.scope)
        inbox.deliver(out, self.box, self.scope)
        self.s.resume_development(selected=["retry"])
        self.s.initialize(
            dict(schema_version=3, candidates=[candidate("retry", "New retry rule.")])
        )
        self.s.prepare()
        inbox.notify(self.s, self.box, self.scope, ["retry"])
        self.s.hand_back()
        inbox.deliver(inbox.freeze(self.s, self.scope), self.box, self.scope)
        (original,) = inbox.search(self.box, "demo", "owner", "after a lost reply")
        (revised,) = inbox.search(self.box, "demo", "owner", "New retry rule.")
        self.assertEqual(
            original["document"], "Check current ownership after a lost reply."
        )
        self.assertEqual(
            original["decision"]["fingerprint"], original["candidate"]["fingerprint"]
        )
        self.assertEqual(original["outcome"], "accept")
        self.assertEqual(revised["document"], "New retry rule.")
        self.assertNotEqual(original["candidate"], revised["candidate"])
        self.assertEqual(revised["outcome"], "pending")
        self.assertIsNone(revised["decision"])
