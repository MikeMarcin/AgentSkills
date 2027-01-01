"""Run installed-style entry points with isolated source and tracker roots."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from project_fixtures import git, init_repo

SKILL = Path(__file__).resolve().parents[1]


class Filing(unittest.TestCase):
    def test_native_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            env = dict(os.environ, IMPLEMENT_RFC_HOME=str(base / "home"))
            draft = base / "work.md"

            def create():
                subprocess.run(
                    [
                        sys.executable,
                        SKILL.parent / "spec-toolkit-core/scripts/draft_issue.py",
                        draft,
                        "--title",
                        "Fix link",
                        "--check",
                        "Read the linked page",
                        "--scope",
                        "Broken guide link",
                        "--origin",
                        "audit",
                        "--epic",
                        "cleanup",
                        "--spec",
                        "docs/guide.md#DOC-1,DOC-2",
                    ],
                    check=True,
                    capture_output=True,
                )

            create()
            original = draft.read_bytes()
            for name, prefix in [
                ("alpha", "APP"),
                ("beta", "LIB"),
                ("personal", "PRS"),
            ]:
                root = base / name
                init_repo(root, token=name)
                link = root / ".agents/skills/spec-toolkit-core"
                link.parent.mkdir(parents=True)
                link.symlink_to(SKILL, target_is_directory=True)

                def call(script, *args, code=0):
                    r = subprocess.run(
                        [
                            sys.executable,
                            link / "scripts" / (script + ".py"),
                            "--repo-root",
                            root,
                            *args,
                        ],
                        env=env,
                        capture_output=True,
                        text=True,
                    )
                    self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                    return json.loads(r.stdout or r.stderr)

                def commit(*paths):
                    git(tracker, "add", "--", *paths)
                    git(
                        tracker,
                        "-c",
                        "user.name=Fixture",
                        "-c",
                        "user.email=test@example.invalid",
                        "commit",
                        "-m",
                        "Local filing",
                    )

                prior = git(root, "rev-parse", "HEAD")
                if name == "personal":
                    tracker = Path(
                        call("personal_tracker", "--json", "init")["workflow_root"]
                    )
                else:
                    tracker = root
                    (root / "docs/issues").mkdir(parents=True)
                    (root / "docs/issues/NEXT_ID").write_text(prefix + "-0001\n")
                    commit("docs/issues/NEXT_ID")
                cap = call(
                    "tracker_capabilities", "--require", "exclusive-claim", code=2
                )
                self.assertEqual(cap["workflow"], str(tracker))
                self.assertFalse(cap["operations"]["export"]["allowed"])
                preview = call("file_issue", draft)
                self.assertEqual(preview["state"], "preview")
                self.assertEqual(preview["spec_problems"], ["docs/guide.md is not in the product repository"])

                def file():
                    return call("file_issue", draft, "--apply")

                reserve = file()
                self.assertEqual(reserve["id"], prefix + "-0001")
                self.assertEqual(file()["state"], "commit-reservation")
                commit(*reserve["paths"])
                pending = call("file_issue", draft)
                self.assertEqual(pending["state"], "reserved")
                self.assertEqual(pending["id"], reserve["id"])
                self.assertFalse((tracker / pending["path"]).exists())
                card = file()
                self.assertEqual(card["state"], "commit-card")
                recovered = call("file_issue", draft)
                self.assertEqual(recovered["state"], "existing")
                self.assertEqual(recovered["path"], card["path"])
                self.assertTrue(git(tracker, "status", "--porcelain", "--", card["path"]))
                commit(card["path"])
                self.assertFalse(git(tracker, "status", "--porcelain", "--", card["path"]))
                self.assertEqual(file()["state"], "existing")

                def inspect():
                    return call(
                        "issue_board", "inspect", card["id"], "--body", "--json"
                    )

                self.assertIn("Broken guide link", inspect()["body"])
                self.assertEqual(inspect()["fields"]["metadata"]["specs"],
                                 [{"path": "docs/guide.md", "checks": ["DOC-1", "DOC-2"]}])
                self.assertEqual(inspect()["fields"]["rfcs"], [])
                self.assertEqual(inspect()["dependencies"], [])
                path = tracker / card["path"]
                path.write_text(path.read_text().replace(',"epic":"cleanup"', ""))
                self.assertNotIn("epic", inspect()["fields"]["metadata"])
                self.assertEqual(inspect()["dependencies"], [])
                self.assertEqual(file()["id"], reserve["id"])
                draft.write_bytes(original + b"changed")
                self.assertIn(
                    "conflict", call("file_issue", draft, "--apply", code=1)["error"]
                )
                draft.unlink()
                create()
                self.assertEqual(file()["id"], prefix + "-0002")
                draft.write_bytes(original)
                if name == "personal":
                    self.assertEqual(git(root, "rev-parse", "HEAD"), prior)
                    self.assertFalse((root / "docs").exists())


class CapabilityMatrix(unittest.TestCase):
    def test_qualification_scope(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        from tracker_capabilities import claim_policy

        scope = dict(project="fixture", version="1", operation="claim")
        observation = dict(scope=scope, reachable=True, writable=True)
        self.assertEqual(claim_policy(scope, observation)["guarantee"], "advisory")
        observation.update(conditional=True, race_winners=1, stale_refused=True)
        self.assertTrue(claim_policy(scope, observation)["exclusive"])
        for delta in [
            dict(writable=False),
            dict(reachable=False),
            dict(stale_refused=False),
            dict(race_winners=2),
            dict(scope=dict(scope, version="2")),
        ]:
            self.assertFalse(
                claim_policy(scope, dict(observation, **delta))["exclusive"]
            )
        self.assertEqual(claim_policy(scope, None)["guarantee"], "unknown")
