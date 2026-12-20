from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_exchange import Profile, Refusal, encode, exchange, fixture, search
from acquire_animation.stage import blocked, stage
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

    def test_bad_bytes_preserve_previous(self):
        s = self.s
        _, key = s.stage()
        for s.raw in (b"preview", RAW[:-1] + b"!"):
            with self.assertRaisesRegex(Refusal, "artifact-mismatch"):
                s.stage()
            self.assertEqual(list(self.root.iterdir()), [self.root / (key + ".source")])
            self.assertEqual(local_read(s.profile, key), RAW)
