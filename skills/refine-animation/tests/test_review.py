from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from refine_animation import digest, Refusal
from refine_animation.review import comparison, decide


class ReviewTest(unittest.TestCase):
    def test_bind_decision(self):
        context = dict(tier="synthetic", project="demo", audience="editor", presentation="camera-v1")
        files = dict(control=b"base", recipe=b"actions", candidate=b"edit", strip=b"frames")
        pending = comparison("q", context, files)
        answer = dict(complete=True, decision="prefer-candidate", fingerprint=digest(pending))

        def apply(record=pending, scope=context, data=files, required="synthetic", result=answer):
            return decide(record, scope, data, required, "simulated", lambda ref: result)

        self.assertEqual(apply()["decision"], "prefer-candidate")
        self.assertEqual(pending["decision"], "pending")
        for partial in (None, dict(answer, complete=False), dict(answer, decision="abstain")):
            self.assertEqual(apply(result=partial), pending)
        with self.assertRaisesRegex(Refusal, "proof-tier"):
            apply(required="runtime")
        with self.assertRaisesRegex(Refusal, "changed-context"):
            apply(scope=dict(context, audience="other"))
        with self.assertRaisesRegex(Refusal, "missing-evidence"):
            apply(data={k: v for k, v in files.items() if k != "strip"})
        for name in files:
            changed = {**files, name: b"different"}
            with self.assertRaisesRegex(Refusal, "artifact-mismatch"):
                apply(data=changed)
            with self.assertRaisesRegex(Refusal, "stale-verdict"):
                apply(comparison("q", context, changed), data=changed)
        for scope in (dict(context, presentation="new"), dict(context, audience="other"),
                      dict(context, tier="runtime")):
            with self.assertRaisesRegex(Refusal, "stale-verdict"):
                apply(comparison("q", scope, files), scope, required=scope["tier"])
