"""Run against fresh local roots only. No command accepts a consumer path."""

import copy
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time
import unittest

from project_fixtures import git, init_repo, write_context
import test_shared_board as fixture
import legacy_rehearsal as adapter


@unittest.skipUnless(os.name == "posix", "Local Unix sockets")
class Switch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.root = self.base / "legacy"
        self.config = init_repo(self.root, token="demo")
        self.config["bookkeeping"] = adapter.board.policy(self.config)
        self.config["bookkeeping"]["parked_on"] = ["human-review"]
        self.config["bookkeeping"]["link_roots"] = ["docs/issues"]
        write_context(self.root, config=self.config)
        self.claims = {"APP-0001": "A stopped, changes inspected, rebind explicitly"}
        self.folder = self.root / "docs/issues"
        for cid, lane, extra in [
            ("APP-0001", "30-in-progress", ""),
            (
                "APP-0002",
                "40-parked",
                'parked_on: "human-review"\nmetadata: {"candidate":"review@v1"}\n',
            ),
            (
                "APP-0003",
                "20-ready",
                'metadata: {"edges":[{"target":"APP-0001","kind":"landing","candidate":"v1"}]}\n',
            ),
        ]:
            path = self.folder / lane / (cid + "-task.md")
            path.parent.mkdir(parents=True)
            path.write_text(f"""---
schema: "implement-rfc.card.v1"
id: "{cid}"
title: "Synthetic guide"
status: "{self.config["lane_statuses"][lane]}"
rfcs: []
depends_on: []
{extra}---

Read the guide.
""")
        (self.folder / "NEXT_ID").write_text("APP-0006\n")
        git(self.root, "add", "docs", ".mask")
        git(self.root, "commit", "-m", "Legacy board with intentional gaps")
        self.legacy("allocate", "--reserve-for", "interrupted")
        git(self.root, "add", "docs")
        git(self.root, "commit", "-m", "Burn reservation")

    def legacy(self, *args, fail=False):
        r = subprocess.run(
            [
                sys.executable,
                fixture.SKILL / "scripts/issue_board.py",
                "--repo-root",
                self.root,
                *args,
                "--json",
            ],
            capture_output=True,
            text=True,
        )
        self.assertEqual(r.returncode, int(fail), r.stdout + r.stderr)
        if fail:
            self.assertIn("lock", r.stdout)
        return json.loads(r.stdout)

    def scan(self):
        return adapter.inventory(self.root, self.config, self.claims)

    def test_history(self):
        with self.assertRaisesRegex(ValueError, "claim"):
            adapter.inventory(self.root, self.config, {})
        shallow = self.base / "shallow"
        git(self.base, "clone", "--depth", "1", self.root.as_uri(), str(shallow))
        with self.assertRaisesRegex(ValueError, "shallow"):
            adapter.inventory(shallow, self.config, self.claims)
        limited = dict(self.config, allocation={"history_limit": 1})
        with self.assertRaises(ValueError):
            adapter.inventory(self.root, limited, self.claims)
        self.assertFalse((self.root / ".git/implement-rfc-board.lock").exists())

    def test_reverse(self):
        snapshot = self.scan()
        self.assertEqual(snapshot["burned"], ["APP-0006"])
        self.assertEqual(snapshot["next"], 7)
        # No enrollment in a real project. Stage bodies in independent Git storage.
        p = fixture.Shared()
        self.addCleanup(p.doCleanups)
        p.base = self.base
        p.a = self.base / "a"
        p.b = self.base / "b"
        p.db = self.base / "db"
        p.db.mkdir(mode=0o700)
        init_repo(p.a)
        git(p.a, "worktree", "add", "-b", "topic", str(p.b))
        items = adapter.stage(snapshot, self.root, p.b)
        cfg = dict(
            realm="fixture",
            sessions={
                "a": "worker",
                "b": "worker",
                "audit": "coordinator",
                "c": "reader",
            },
        )
        lock = adapter.freeze(self.root, self.config, snapshot, p.db, cfg, items)
        store = p.db / "board.sqlite"
        before = adapter.snapshot_db(store)
        changes, paths = adapter.project(snapshot, before, p.a, self.root, self.config)
        self.assertEqual(set(paths), set(snapshot["cards"]))
        self.assertEqual(paths["APP-0002"], snapshot["cards"]["APP-0002"]["path"])
        self.assertIn("50-blocked", paths["APP-0003"])
        self.legacy("allocate", "--reserve-for", "second", fail=True)
        self.legacy("move", "APP-0001", "--to", "20-ready", fail=True)
        lock.write_text(adapter.digest(adapter.encode(cfg)))
        p.start()
        snap = self.base / "observed"
        p.call("c", "read", snapshot=snap)
        p.call("a", "claim", "rebind", id="APP-0001", root=p.a, snapshot=snap)
        p.call(
            "b", "claim", "pending", id="APP-0002", root=p.b, snapshot=snap, fail=True
        )
        early = self.base / "early"
        adapter.backup(store, early)
        draft = self.base / "draft.md"
        subprocess.run(
            [
                sys.executable,
                fixture.SKILL.parent / "spec-toolkit-core/scripts/draft_issue.py",
                draft,
                "--title",
                "Follow-up",
                "--scope",
                "Read guide",
                "--check",
                "Open it",
            ],
            check=True,
            capture_output=True,
        )
        start = time.perf_counter()
        result = p.call("b", "reserve", "later", source=draft)
        reserve_ms = (time.perf_counter() - start) * 1000
        self.assertEqual(result["receipt"]["result"]["map"], {"DRAFT-0001": "APP-0007"})
        p.publish(draft)
        snap = self.base / "active"
        p.call("a", "read", snapshot=snap)
        p.call(
            "a",
            "finish",
            "done",
            snapshot=snap,
            id="APP-0001",
            root=p.a,
            evidence="local-check",
        )
        p.call("b", "claim", "new", snapshot=snap, id="APP-0007", root=p.b)
        snap = self.base / "before-pause"
        p.call("b", "read", snapshot=snap)
        p.call(
            "b",
            "pause",
            "hold",
            snapshot=snap,
            id="APP-0007",
            root=p.b,
            evidence="new-review@v2",
        )
        times = []
        for _ in range(10):
            start = time.perf_counter()
            p.call("c", "read")
            times.append((time.perf_counter() - start) * 1000)
        p.stop(p.server)
        p.call("a", "read", fail=True)
        final = adapter.snapshot_db(store)
        with self.assertRaisesRegex(ValueError, "incomplete state"):
            adapter.verify_restore(early, final)
        lock.write_text("frozen")
        self.legacy("allocate", "--reserve-for", "still-frozen", fail=True)
        with self.assertRaisesRegex(ValueError, "fenced"):
            adapter.shared_board.check_writer(cfg)
        backup = self.base / "verified"
        adapter.backup(store, backup)
        start = time.perf_counter()
        restore = self.base / "restored"
        adapter.backup(backup, restore)
        restored = adapter.verify_restore(restore, final)
        self.assertEqual(restored, final)
        restore_ms = (time.perf_counter() - start) * 1000
        self.assertEqual(len(restored["journal"]), 6)
        self.assertEqual(restored["journal"][1]["receipt"], result["receipt"])
        # Reconnect only the verified copy, advancing the epoch before worker reuse.
        store.rename(self.base / "retained")
        restore.rename(store)
        lock.write_text(adapter.digest(adapter.encode(cfg)))
        p.start()
        p.call(
            "audit",
            "restore",
            "advance",
            snapshot=snap,
            reason="Verified journal and retained effects",
        )
        p.call("b", "claim", "stale", snapshot=snap, id="APP-0007", root=p.b, fail=True)
        lock.write_text("frozen")
        denied = p.call("b", "reserve", "fenced", source=draft, fail=True)
        self.assertIn("fenced", denied["error"])
        self.assertEqual(p.call("b", "lookup", "later")["receipt"], result["receipt"])
        p.stop(p.server)
        lock.write_text("frozen")
        latest = adapter.snapshot_db(store)
        self.assertNotEqual(latest["state"]["epoch"], before["state"]["epoch"])
        broken = copy.deepcopy(latest)
        del broken["state"]["items"]["APP-0002"]
        with self.assertRaisesRegex(ValueError, "missing legacy"):
            adapter.project(snapshot, broken, p.a, self.root, self.config)
        self.legacy("allocate", "--reserve-for", "on-mismatch", fail=True)
        start = time.perf_counter()
        self.assertEqual(self.scan(), snapshot)
        changes, paths = adapter.project(snapshot, latest, p.a, self.root, self.config)
        self.assertEqual(len(paths), 4)
        self.assertIn("60-done", paths["APP-0001"])
        self.assertIn("40-parked", paths["APP-0007"])
        held = latest["state"]["items"]["APP-0007"]
        self.assertIsNone(held["owner"])
        self.assertEqual(held["evidence"][-1]["reference"], "new-review@v2")
        receipt = self.base / "reverse.json"
        receipt.write_bytes(
            adapter.encode(dict(original=snapshot, export=latest, paths=paths))
        )
        self.assertEqual(json.loads(receipt.read_bytes())["export"], latest)
        adapter.issue_board.apply_changes(
            changes, {k: k.read_bytes() if k.exists() else None for k in changes}
        )
        git(self.root, "add", "docs")
        git(self.root, "commit", "-m", "Reviewed reverse projection")
        restored = adapter.inventory(self.root, self.config, {})
        self.assertEqual(restored["next"], 8)
        self.assertEqual(restored["receipts"], snapshot["receipts"])
        self.assertEqual(
            restored["cards"]["APP-0002"]["fields"],
            snapshot["cards"]["APP-0002"]["fields"],
        )
        edge = restored["cards"]["APP-0003"]["fields"]
        self.assertEqual(
            edge["metadata"], snapshot["cards"]["APP-0003"]["fields"]["metadata"]
        )
        self.assertEqual(edge["blocked_by"], "reconcile-shared-state")
        self.assertEqual(lock.read_text(), "frozen")
        with self.assertRaisesRegex(ValueError, "fenced"):
            adapter.shared_board.check_writer(cfg)
        lock.unlink()
        self.assertEqual(
            self.legacy("allocate", "--reserve-for", "next")["ids"], ["APP-0008"]
        )
        reverse_ms = (time.perf_counter() - start) * 1000
        with self.assertRaisesRegex(ValueError, "fenced"):
            adapter.shared_board.check_writer(cfg)
        print(
            json.dumps(
                dict(
                    reserve_ms=reserve_ms,
                    median_ms=median(times),
                    max_ms=max(times),
                    restore_ms=restore_ms,
                    reverse_ms=reverse_ms,
                    db=store.stat().st_size,
                    journal_bytes=receipt.stat().st_size,
                )
            )
        )
