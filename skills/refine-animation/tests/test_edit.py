from math import dist
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "skills/acquire-animation/tests"))
sys.path.insert(0, str(ROOT / "skills/refine-animation/scripts"))
from test_stage import Session
from refine_animation import decode, digest, encode, Refusal
from refine_animation.edit import build, evaluate
from rigs import CEDAR, REED, PAD, MARKER, edit_plan, performance


class EditTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.session = Session(Path(tmp.name).resolve(), performance())
        self.receipt, self.key = self.session.stage()

    def replay(self, target, plan, approved=None):
        s = self.session
        return build(s.profile, self.receipt, self.key, s.resolve, target, plan, approved or digest(plan))

    def test_fresh_replay(self):
        for target in (CEDAR, REED):
            results = []
            for _ in range(2):
                with tempfile.TemporaryDirectory() as workspace:
                    edit = self.replay(target, edit_plan(target))
                    path = Path(workspace) / "action.json"
                    path.write_bytes(encode(edit))
                    reopened = decode(path.read_bytes())
                    poses = evaluate(target, reopened["editable"], 25)
                    self.assertEqual(poses, reopened["export"])
                    self.assertEqual(poses[12]["tip"], MARKER)
                    for i in range(6, 17):
                        self.assertEqual(poses[i]["plant"], PAD)
                    if target is CEDAR:
                        self.assertNotEqual(edit["solve"], edit["editable"])
                        for pose in poses:
                            self.assertAlmostEqual(dist(pose["elbow"], pose["tip"]), .28, places=7)
                    else:
                        self.assertIn("third", poses[12])
                        self.assertNotIn("elbow", poses[12])
                    results.append(digest(reopened))
            self.assertEqual(results[0], results[1])

    def test_stale_or_incompatible(self):
        plan = edit_plan(CEDAR)
        with self.assertRaisesRegex(Refusal, "stale-map"):
            self.replay(dict(CEDAR, arm=[.34, .30]), plan)
        with self.assertRaisesRegex(Refusal, "unreviewed-plan"):
            self.replay(CEDAR, dict(plan, edits={}), digest(plan))
        with self.assertRaisesRegex(Refusal, "unreachable"):
            self.replay(CEDAR, dict(plan, edits={}))
        with self.assertRaisesRegex(Refusal, "hand-keys-required"):
            self.replay(REED, dict(plan, target_rest=digest(REED)))
        with self.assertRaisesRegex(Refusal, "missing-control"):
            manual = edit_plan(REED)
            del manual["beats"]["padC"]
            self.replay(REED, manual)
