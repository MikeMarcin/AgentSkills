"""Two worktrees and independent CLI clients. No network service or live tracker."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

from project_fixtures import git

SKILL = Path(__file__).resolve().parents[1]
BOARD = SKILL / "scripts/shared_board.py"


@unittest.skipUnless(os.name == "posix", "Unix local pilot")
class Shared(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.initialize()

    def initialize(self):
        self.db = self.base / "service"
        self.db.mkdir(mode=0o700)
        self.a = self.base / "a"
        self.b = self.base / "b"
        self.a.mkdir()
        git(self.a, "init", "-b", "main")
        git(self.a, "config", "user.name", "fixture")
        git(self.a, "config", "user.email", "fixture@example.invalid")
        git(self.a, "commit", "--allow-empty", "-m", "start")
        self.initial = git(self.a, "rev-parse", "HEAD")
        git(self.a, "worktree", "add", "-b", "topic", str(self.b))
        self.config = dict(
            **self.extra_config(),
            realm="fixture",
            project="demo",
            prefix="APP",
            next=dict(issue=1, rfc=1),
            sessions={
                "a": "worker",
                "b": "worker",
                "audit": "coordinator",
                "c": "reader",
            },
        )
        (self.db / "config.json").write_text(json.dumps(self.config))
        self.start()
        self.pack = self.base / "pack"
        (self.pack / "issues").mkdir(parents=True)
        ids = ["DRAFT-0001", "DRAFT-0002"]
        for i, cid in enumerate(ids):
            (self.pack / "issues" / (cid + "-demo.md")).write_text(f"""---
schema: implement-rfc.card.v1
id: {cid}
status: Backlog
title: Verify the link
rfcs: []
depends_on: {json.dumps(ids[:i])}
---

Inspect the result.
""")
        plan = dict(
            schema="implement-rfc.milestone-plan.v1",
            id="guide",
            scope=dict(issues=ids),
            milestones=[
                dict(
                    id="one",
                    outcome="Readers can navigate",
                    work=[dict(issue=i) for i in ids],
                    depends_on=[],
                    exit_criteria=["Follow the link"],
                    boundary="Fixture only",
                )
            ],
            coverage="complete",
        )
        (self.pack / "milestone-plan.json").write_text(json.dumps(plan))
        self.draft = self.base / "single.md"
        subprocess.run(
            [
                sys.executable,
                SKILL.parent / "spec-toolkit-core/scripts/draft_issue.py",
                self.draft,
                "--title",
                "Repair link",
                "--scope",
                "Fix guide",
                "--check",
                "Read linked page",
                "--origin",
                "audit",
            ],
            check=True,
            capture_output=True,
        )

    def extra_config(self):
        return {}

    def start(self):
        self.server = subprocess.Popen(
            [sys.executable, BOARD, "serve", self.db], stdout=subprocess.PIPE, text=True
        )
        self.addCleanup(self.stop, self.server)
        self.assertEqual(self.server.stdout.readline().strip(), "ready")

    def stop(self, server):
        if server.poll() is None:
            server.send_signal(signal.SIGINT)
            server.wait(timeout=5)
        server.stdout.close()

    def command(self, actor, action, key=None, **kw):
        argv = [sys.executable, BOARD, action, self.db / actor]
        if key:
            kw.update(key=key, journal=self.base / (actor + "-" + key))
        for name, value in kw.items():
            argv.extend(["--" + name, str(value)])
        return argv

    def call(self, actor, action, key=None, fail=False, **kw):
        r = subprocess.run(
            self.command(actor, action, key, **kw),
            cwd=self.b if actor == "b" else self.a,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, int(fail), r.stdout + r.stderr)
        return json.loads(r.stdout)

    def publish(self, src):
        self.call("b", "render", source=src, output=self.b)
        git(self.b, "add", "issues")
        if src.is_dir():
            git(self.b, "add", "milestone-plan.json")
        git(self.b, "commit", "-m", "Topic body")
        head = git(self.b, "rev-parse", "HEAD")
        self.call(
            "audit",
            "publish",
            "bad-" + src.name,
            root=self.a,
            ref="refs/heads/missing",
            commit=head,
            source=src,
            fail=True,
        )
        return self.call(
            "audit",
            "publish",
            "verify-" + src.name,
            root=self.a,
            ref="refs/heads/topic",
            commit=head,
            source=src,
        )

    def test_intake(self):
        subprocess.run(
            self.command("a", "reserve", "pack", source=self.pack),
            cwd=self.a,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        self.stop(self.server)
        self.start()
        retry = subprocess.Popen(
            self.command("a", "replay", "pack"), cwd=self.a, stdout=subprocess.PIPE
        )
        filing = self.call("b", "reserve", "file", source=self.draft)
        original = json.loads(retry.communicate(timeout=10)[0])
        self.assertEqual(
            original["receipt"], self.call("a", "lookup", "pack")["receipt"]
        )
        self.assertEqual(filing["current"]["next"]["issue"], 4)
        self.assertEqual(
            original["receipt"]["result"]["map"],
            self.call("b", "reserve", "other", source=self.pack)["receipt"]["result"][
                "map"
            ],
        )
        other = self.pack / "extra"
        other.write_text("changed")
        self.call("b", "reserve", "different", source=self.pack, fail=True)
        other.unlink()
        self.call("c", "reserve", "no", source=self.draft, fail=True)
        self.assertEqual(self.call("a", "read")["current"]["next"]["issue"], 4)
        self.publish(self.pack)
        self.assertEqual(
            json.loads((self.b / "milestone-plan.json").read_text())["milestones"][0][
                "exit_criteria"
            ],
            ["Follow the link"],
        )
        self.publish(self.draft)
        self.assertEqual(git(self.a, "rev-parse", "main"), self.initial)
        body = self.call("a", "resolve", id="APP-0003", root=self.a)
        self.assertNotIn("status:", body["body"])
        self.assertIn("Fix guide", body["body"])
        path = self.b / "issues/APP-0003.md"
        path.write_text(path.read_text() + "Edited on topic.\n")
        git(self.b, "commit", "-am", "Edit body")
        self.assertEqual(self.call("a", "resolve", id="APP-0003", root=self.a), body)
        git(self.a, "merge", "--ff-only", "topic")
        self.assertEqual(
            (self.a / "issues/APP-0003.md").read_bytes(), path.read_bytes()
        )

    def race(self):
        self.call("a", "reserve", "ad-hoc", source=self.draft)
        self.publish(self.draft)
        cid = "APP-0001"
        return self.contest(cid)

    def contest(self, cid):
        before = self.base / "ready"
        self.call("b", "read", snapshot=before)
        jobs = {
            name: subprocess.Popen(
                self.command(name, "claim", "race", snapshot=before, id=cid, root=root),
                cwd=root,
                stdout=subprocess.DEVNULL,
            )
            for name, root in [("a", self.a), ("b", self.b)]
        }
        codes = {name: job.wait(timeout=10) for name, job in jobs.items()}
        self.assertEqual(sorted(codes.values()), [0, 1])
        owner = next(name for name in jobs if not codes[name])
        other = "b" if owner == "a" else "a"
        lost = self.base / "won"
        original = self.call(owner, "lookup", "race", snapshot=lost)
        self.assertEqual(original["receipt"]["result"]["binding"]["owner"], owner)
        self.call(
            "audit",
            "reassign",
            "take",
            snapshot=lost,
            id=cid,
            root=self.a,
            to=other,
            reason="Writer stopped and edits inspected",
        )
        replay = self.call(owner, "replay", "race")
        self.assertEqual(replay["receipt"], original["receipt"])
        self.assertEqual(replay["current"]["items"][cid]["owner"], other)
        for action in ("release", "submit", "attach", "finish"):
            self.call(
                owner,
                action,
                "stale-" + action,
                snapshot=lost,
                id=cid,
                root=self.a,
                evidence="old",
                fail=True,
            )
        return other

    def test_sessions(self):
        owner = self.race()
        snap = self.base / "last"
        self.call(owner, "read", snapshot=snap)
        self.stop(self.server)
        data = self.call(owner, "offline", snapshot=snap)
        self.assertEqual(data["ownership"], "unknown")
        self.assertGreaterEqual(data["age_seconds"], 0)
        self.call(
            owner, "claim", "down", snapshot=snap, id="APP-0001", root=self.a, fail=True
        )
        path = self.b / "issues/APP-0001.md"
        path.write_text(path.read_text() + "New check\n")
        git(self.b, "commit", "-am", "Edit")
        (self.b / "local").write_text("unpublished")
        self.start()
        self.call(
            "audit",
            "revise",
            "update",
            snapshot=snap,
            id="APP-0001",
            root=self.a,
            reason="Reviewed changed check",
            ref="refs/heads/topic",
            commit=git(self.b, "rev-parse", "HEAD"),
        )
        self.call(
            owner,
            "finish",
            "outdated",
            snapshot=snap,
            id="APP-0001",
            root=self.a,
            evidence="old",
            fail=True,
        )
        snap = self.base / "new"
        self.call(owner, "read", snapshot=snap)
        self.call(
            "audit", "restore", "rotate", snapshot=snap, reason="reconciled backup"
        )
        self.call(
            owner,
            "claim",
            "epoch",
            snapshot=snap,
            id="APP-0001",
            root=self.a,
            fail=True,
        )
        self.assertEqual((self.b / "local").read_text(), "unpublished")

    def test_done_and_cycle(self):
        self.call("a", "reserve", "two", source=self.pack)
        self.publish(self.pack)

        def step(action, key, cid, actor="a", **kw):
            path = self.base / (key + "-read")
            self.call(actor, "read", snapshot=path)
            return self.call(
                actor, action, key, id="APP-000" + cid, snapshot=path, root=self.a, **kw
            )

        step("claim", "early", "2", fail=True)
        target = self.b / "issues/APP-0001.md"
        original = target.read_text()
        for key, links in (
            ("cycle", 'depends_on: ["APP-0002"]'),
            ("external", 'depends_on: []\nexternal_depends_on: ["other:EXT-0001"]'),
            ("restore-body", "depends_on: []"),
        ):
            target.write_text(original.replace("depends_on: []", links))
            git(self.b, "commit", "-am", key)
            step(
                "revise",
                key,
                "1",
                "audit",
                ref="refs/heads/topic",
                commit=git(self.b, "rev-parse", "HEAD"),
                reason="Inspect dependency change",
            )
            if key != "restore-body":
                step("claim", key + "-blocked", "1", fail=True)
        step("claim", "ready1", "1")
        step("finish", "done1", "1", evidence="Check recorded")
        step("claim", "ready2", "2")
