from copy import deepcopy
from datetime import datetime, timezone
import errno
import os
from pathlib import Path
import tempfile
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

from test_exchange import Profile, Refusal, encode, exchange, fixture, search
import acquire_animation.receipt
from acquire_animation.stage import blocked, stage
import refine_animation.receipt
from refine_animation.receipt import local_read, reopen

RAW = b"owned synthetic original"


class Session:
    """A disposable curator with explicit visibility, grants and read accounting."""

    def __init__(self, root, raw=RAW):
        self.profile = Profile("demo", "fixture-editor", "artist", "adapter", root, "demo-scope")
        self.q, self.catalog = fixture()
        self.q["uses"] += ["store", "share-edit"]
        self.raw = raw
        self.reads = []
        self.rules = {}
        self.consent = True
        self.providers = {"adapter": lambda p, q: self.catalog}
        for row in self.catalog["hits"]:
            take = row["take"]
            take["source"] = exchange.artifact(take["take_id"], "1", raw)
            row["preview"] = exchange.artifact("proxy", "1", b"preview")
        self.lookup()

    def visible(self, p, take, artifact, use):
        return take["take_id"] != "secret"

    def lookup(self):
        self.results, self.key = search(self.profile, self.q, self.providers, self.visible)

    def resolve(self, p, take, use):
        if not self.consent:
            return None
        return dict(dict(project=p.project, audience=p.audience, use=use, decision="allow",
                         policy_revision="local-v1", artifact_sha256=take["source"]["sha256"],
                         valid_until="2099-01-01T00:00:00Z", evidence_ref="fixture-clearance"),
                    **self.rules.get(use, {}))

    def read(self, p, take):
        self.reads.append(take["take_id"])
        return self.raw

    def stage(self, take_id="step-01"):
        return stage(self.profile, self.q, self.results, self.key, take_id, "r1",
                     providers=self.providers, visible=self.visible, resolve=self.resolve,
                     read_original=self.read)


class StageTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.s = Session(self.root)

    def test_one_selection_and_recheck(self):
        s = self.s
        receipt, key = s.stage()
        self.assertEqual(s.reads, ["step-01"])
        self.assertEqual(receipt["checkout"]["state"], "pending")
        self.assertEqual(len(list(self.root.iterdir())), 1)
        self.assertNotIn(str(self.root).encode(), encode(receipt))
        self.assertNotIn(b"secret", encode(receipt))
        self.assertEqual(reopen(s.profile, receipt, key, s.resolve, local_read), RAW)
        changed = deepcopy(receipt)
        changed["query"]["limit"] = 2
        with self.assertRaisesRegex(ValueError, "receipt-mismatch"):
            reopen(s.profile, changed, key, s.resolve, local_read)
        s.rules["share-edit"] = {"decision": "deny"}
        with self.assertRaisesRegex(ValueError, "denied:share-edit"):
            reopen(s.profile, receipt, key, s.resolve, self.fail)
        s.rules.clear()
        with self.assertRaisesRegex(ValueError, "artifact-mismatch"):
            reopen(s.profile, receipt, key, s.resolve, lambda *_: b"preview")

    def test_refuse_before_read(self):
        s = self.s
        for rule, reason in (({"decision": "deny"}, "denied:share-edit"),
                             ({"decision": "unknown"}, "denied:share-edit"),
                             ({"valid_until": "2000-01-01T00:00:00Z"}, "expired:share-edit"),
                             ({"audience": "other"}, "grant-scope:share-edit"),
                             ({"policy_revision": "older"}, "conflicting-grant")):
            s.rules["share-edit"] = rule
            with self.assertRaisesRegex(Refusal, reason):
                s.stage()
        s.rules.clear()
        s.consent = False
        with self.assertRaisesRegex(Refusal, "missing-grant"):
            s.stage()
        s.consent = True
        with self.assertRaisesRegex(Refusal, "unavailable-selection"):
            s.stage("secret")
        s.catalog["snapshot"] = "changed"
        with self.assertRaisesRegex(Refusal, "stale-snapshot"):
            s.stage()
        s.lookup()
        s.q["limit"] += 1
        with self.assertRaisesRegex(Refusal, "selection-mismatch"):
            s.stage()
        self.assertEqual(s.reads, [])
        self.assertEqual(list(self.root.iterdir()), [])

    def test_blocked_record(self):
        s = self.s
        take = s.results["hits"][0]["take"]
        self.assertNotIn("preview", s.results["hits"][0])
        s.rules["read"] = {"decision": "deny"}
        denial = s.resolve(s.profile, take, "read")
        record = blocked(s.q, s.results, take, denial)
        self.assertEqual(record["state"], "blocked")
        self.assertNotIn("staged", record)
        self.assertEqual(s.reads, [])
        with self.assertRaisesRegex(Refusal, "selection-mismatch"):
            blocked(s.q, s.results, dict(take, track="unlisted"), denial)

    def refuse(self, reason, left=()):
        """No disk error, which would name a file, may stay attached to the refusal."""
        with self.assertRaises(Refusal) as caught:
            self.s.stage()
        self.assertEqual(caught.exception.args, (reason,))
        if reason != "cleanup-failed":
            self.assertEqual(self.left(), list(left))
        self.assertIsNone(caught.exception.__context__)
        self.assertIsNone(caught.exception.__cause__)

    def left(self):
        return list(self.root.iterdir())

    def test_failure_after_link(self):
        link, unlink = os.link, os.unlink

        def reports_failure(source, target):
            link(source, target)
            raise OSError(errno.EIO, "I/O error", str(source), None, str(target))

        fails_once = mock.Mock(wraps=unlink, side_effect=[
            OSError(errno.EIO, "I/O error", str(self.root)), mock.DEFAULT, mock.DEFAULT])
        for name, fault in (("link", reports_failure), ("unlink", fails_once)):
            with self.subTest(name):
                with mock.patch.object(os, name, fault):
                    self.refuse("staging-failed")

    def test_interrupt_after_link(self):
        interrupted = mock.Mock(wraps=os.unlink, side_effect=[
            KeyboardInterrupt, mock.DEFAULT, mock.DEFAULT])
        with mock.patch.object(os, "unlink", interrupted):
            with self.assertRaises(KeyboardInterrupt):
                self.s.stage()
        self.assertEqual(self.left(), [])

    def test_failure_before_link(self):
        full = OSError(errno.ENOSPC, "No space left on device", str(self.root))
        for module, name in ((os, "link"), (tempfile, "mkstemp")):
            with self.subTest(name):
                with mock.patch.object(module, name, side_effect=full):
                    self.refuse("staging-failed")

    def test_failed_removal_has_its_own_reason(self):
        broken = OSError(errno.EIO, "I/O error", str(self.root))
        with mock.patch.object(os, "unlink", side_effect=broken):
            self.refuse("cleanup-failed")

    def test_already_staged_keeps_earlier_file(self):
        now = datetime.now(timezone.utc)
        with mock.patch("acquire_animation.stage.datetime") as clock:
            clock.now.return_value = now  # The same receipt gives the same key.
            _, key = self.s.stage()
            earlier = self.root / (key + ".source")
            before = earlier.stat()
            self.refuse("already-staged", [earlier])
            with mock.patch.object(os, "unlink", side_effect=OSError(errno.EIO, "I/O error")):
                self.refuse("cleanup-failed")
        after = earlier.stat()
        self.assertEqual((after.st_ino, after.st_mtime_ns), (before.st_ino, before.st_mtime_ns))
        self.assertEqual(local_read(self.s.profile, key), RAW)

    def test_refusals_drop_the_original_error(self):
        denied = PermissionError(errno.EACCES, "Permission denied", str(self.root))
        with mock.patch.object(self.s, "read", side_effect=denied):
            self.refuse("read-failed")
        for package in (acquire_animation, refine_animation):
            with self.subTest(package.__name__), self.assertRaises(package.Refusal) as caught:
                package.decode(b'{"private": ')
            self.assertIsNone(caught.exception.__context__)
            with self.subTest(package.__name__), self.assertRaises(package.Refusal) as caught:
                package.exchange.validate(dict(self.s.q, private={1, 2}))
            self.assertIsNone(caught.exception.__context__)
            with mock.patch.object(Path, "is_file", side_effect=denied):
                for call in (lambda: package.profile(self.root),
                             lambda: package.receipt.local_read(self.s.profile, "0" * 64)):
                    with self.subTest(package.__name__), self.assertRaises(package.Refusal) as caught:
                        call()
                    self.assertIsNone(caught.exception.__context__)

    def test_bad_bytes_preserve_previous(self):
        s = self.s
        _, key = s.stage()
        for s.raw in (b"preview", RAW[:-1] + b"!"):
            with self.assertRaisesRegex(Refusal, "artifact-mismatch"):
                s.stage()
            self.assertEqual(list(self.root.iterdir()), [self.root / (key + ".source")])
            self.assertEqual(local_read(s.profile, key), RAW)
