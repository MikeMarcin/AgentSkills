from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/acquire-animation/scripts"))
sys.path.insert(0, str(ROOT / "skills/refine-animation/scripts"))

from acquire_animation import Profile, Refusal, decode, digest, encode
from acquire_animation import exchange
from acquire_animation.search import listing, search
from refine_animation import exchange as other


def examples():
    return decode((exchange.PACKAGE / "references/examples.json").read_bytes())


def fixture():
    query, results, _, _ = examples()
    hit = results["hits"][0]
    catalog = {k: results[k] for k in ("snapshot", "coverage", "as_of", "hits")}
    for identifier in ("z-last", "a-first", "secret", "wrong", "unsure", "none"):
        row = deepcopy(hit)
        row["take"]["take_id"] = identifier
        row["take"]["support"] = {"wrong": "right", "unsure": "unknown", "none": "none"}.get(identifier, "left")
        catalog["hits"].append(row)
    return query, catalog


class ExchangeTest(unittest.TestCase):
    def test_examples(self):
        for side in (exchange, other):
            records = decode((side.PACKAGE / "references/examples.json").read_bytes())
            self.assertEqual(records, examples())
            for record in records:
                self.assertEqual(side.validate(decode(encode(record))), record)
            side.bind(*records[:3])

    def test_bad_json(self):
        for raw in (b'{', b'{"v":NaN}', b'1e999', b'Infinity', b'"\xff"'):
            with self.assertRaisesRegex(Refusal, "invalid-json"):
                decode(raw)
        with self.assertRaisesRegex(Refusal, "duplicate-key"):
            decode(b'{"nested":{"id":1,"id":1}}')

    def test_bad_records(self):
        q, r, c, v = examples()
        for version in ("animation-exchange/2.0", "animation-exchange/0.9"):
            with self.assertRaisesRegex(Refusal, "contract-version"):
                exchange.validate(dict(q, contract=version))
        for change, reason in (({"end_exclusive": 22}, "invalid-range"),
                               ({"first": 25}, "invalid-range"),
                               ({"timebase": {"numerator": 1, "denominator": 0}}, "invalid-rate")):
            with self.assertRaisesRegex(Refusal, reason):
                exchange.validate(dict(c, take={**c["take"], **change}))
        for item, reason in ((dict(r, as_of="2026-02-30T02:00:00Z"), "invalid-time"),
                             (dict(r, hits=r["hits"] * 2), "ambiguous-selector"),
                             (dict(r, coverage="unavailable"), "invalid-results"),
                             (dict(q, limit=21), "invalid-query"), (dict(q, path="x"), "invalid-query"),
                             (dict(c, state="blocked"), "invalid-checkout"),
                             (dict(v, decision="revise"), "invalid-review")):
            with self.assertRaisesRegex(Refusal, reason):
                exchange.validate(item)
        for item, reason in ((dict(c, snapshot="stale"), "stale-snapshot"),
                             (dict(c, take=dict(c["take"], track="other")), "selection-mismatch"),
                             (dict(c, grants=c["grants"][:1]), "missing-grant")):
            with self.assertRaisesRegex(Refusal, reason):
                exchange.bind(q, r, item)
        with self.assertRaisesRegex(Refusal, "grant-scope"):
            exchange.bind(dict(q, audience="public"), r, c)
        with self.assertRaisesRegex(Refusal, "changed-artifact"):
            exchange.validate(dict(r, hits=[dict(r["hits"][0], preview=dict(c["staged"], bytes=42))]))

    def test_search(self):
        q, catalog = fixture()

        def visible(profile, take, artifact, use):
            return take["take_id"] != "secret"

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            providers = {"local": listing(path), "adapter": lambda p, q: catalog}

            def run(adapter, query=q):
                p = Profile("demo", "fixture-editor", "editor", adapter, Path(tmp), "scope")
                return search(p, query, providers, visible)[0]

            self.assertEqual(run("absent")["diagnostics"], ["missing-provider"])
            self.assertEqual(run("local")["diagnostics"], ["missing-catalog"])
            path.write_bytes(encode(catalog))
            local = run("local")
            catalog["hits"].reverse()
            self.assertEqual(run("adapter"), local)
            self.assertEqual([h["take"]["take_id"] for h in local["hits"]], ["a-first", "step-01", "z-last"])
            self.assertNotIn(b"secret", encode(local))
            self.assertEqual(run("adapter", dict(q, limit=1))["hits"], local["hits"][:1])
            with self.assertRaisesRegex(Refusal, "result-limit"):
                exchange.bind(dict(q, limit=2), local)
            with self.assertRaisesRegex(Refusal, "scope-mismatch"):
                run("adapter", dict(q, audience="other"))
            catalog["hits"] = []
            for coverage, reason in (("partial", "partial-catalog"), ("unavailable", "unavailable-catalog"),
                                     ("complete", "no-eligible-performance")):
                catalog["coverage"] = coverage
                self.assertEqual(run("adapter")["diagnostics"], [reason])
