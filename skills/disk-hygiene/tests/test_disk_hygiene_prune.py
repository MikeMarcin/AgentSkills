"""Offline disposable-fixture tests for guarded prune plan/apply, worktree declutter and TTL salvage (RFC-ASK-0026 AC01–AC05)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
CLI_SCRIPT = SCRIPTS_DIR / "disk_hygiene.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_isolation import isolate_config, isolated_env, make_stale_worktree  # noqa: E402
import dh_plan  # noqa: E402


def _run_cli(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None):
    full_env = isolated_env()
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, "-B", str(CLI_SCRIPT), *args],
        cwd=str(cwd) if cwd else None,
        env=full_env,
        capture_output=True,
        text=True,
        check=False,
    )


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.setdefault("GIT_AUTHOR_NAME", "Fixture Tester")
    env.setdefault("GIT_AUTHOR_EMAIL", "fixture@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "Fixture Tester")
    env.setdefault("GIT_COMMITTER_EMAIL", "fixture@example.invalid")
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"git {' '.join(args)} failed in {repo}: {proc.stderr}")
    return proc


def _init_repo(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    (repo / ".gitignore").write_text("build/\n", encoding="utf-8")
    (repo / "README.md").write_text("hello\n", encoding="utf-8")
    _git(repo, "add", ".gitignore", "README.md")
    _git(repo, "commit", "-m", "initial commit")


def _backdate_tree(root: Path, days_ago: float = 15.0) -> None:
    old = time.time() - days_ago * 86400.0
    for dirpath, _dirnames, filenames in os.walk(root, topdown=False):
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                os.utime(p, (old, old), follow_symlinks=False)
            except (OSError, NotImplementedError):
                pass
        try:
            os.utime(dirpath, (old, old))
        except OSError:
            pass


def _write_config(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(isolate_config(data, path), indent=2) + "\n", encoding="utf-8")
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestDiskHygienePrune(unittest.TestCase):
    def test_ac01_deterministic_plan_hash_apfs_set_math_and_approval_gate(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            copy_a = staging / "copy-a"
            copy_b = staging / "copy-b"
            copy_a.mkdir(parents=True)
            copy_b.mkdir(parents=True)

            payload_size = 2 * 1024 * 1024  # 2 MiB
            src_blob = copy_a / "blob.bin"
            src_blob.write_bytes(b"X" * payload_size)

            apfs_cloned = False
            if sys.platform == "darwin":
                clone_proc = subprocess.run(
                    ["cp", "-c", str(src_blob), str(copy_b / "blob.bin")],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                apfs_cloned = clone_proc.returncode == 0
            if not apfs_cloned:
                shutil.copy2(src_blob, copy_b / "blob.bin")

            _backdate_tree(staging, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "copy-*")],
                    "snapshot_dir": str(root / "snaps"),
                },
            )

            scan_file = root / "scan.json"
            scan_res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
            self.assertEqual(scan_res.returncode, 0, msg=scan_res.stdout + scan_res.stderr)
            scan_file.write_text(scan_res.stdout, encoding="utf-8")
            scan_data = json.loads(scan_res.stdout)
            by_path = {it["path"]: it for it in scan_data["items"]}
            id_a = by_path[str(copy_a.resolve())]["id"]
            id_b = by_path[str(copy_b.resolve())]["id"]

            # Plan selecting ONLY copy-a twice -> deterministic plan_hash
            plan_a_path = root / "plan-a.json"
            p1 = _run_cli(["plan", "--config", str(cfg), "--from-scan", str(scan_file), "--items", id_a, "--out", str(plan_a_path), "--json"])
            self.assertEqual(p1.returncode, 0, msg=p1.stdout + p1.stderr)
            time.sleep(1.05)  # force different generated_at second
            p2 = _run_cli(["plan", "--config", str(cfg), "--items", id_a, "--json"])
            self.assertEqual(p2.returncode, 0, msg=p2.stdout + p2.stderr)

            d1 = json.loads(p1.stdout)
            d2 = json.loads(p2.stdout)
            self.assertEqual(d1["schema"], "disk-hygiene.plan.v1")
            self.assertEqual(d1["plan_hash"], d2["plan_hash"])
            self.assertEqual(len(d1["plan_hash"]), 64)

            # Plan selecting BOTH copy-a and copy-b -> APFS set-level reclaim math
            plan_both_path = root / "plan-both.json"
            pb = _run_cli(["plan", "--config", str(cfg), "--items", id_a, id_b, "--out", str(plan_both_path), "--json"])
            self.assertEqual(pb.returncode, 0, msg=pb.stdout + pb.stderr)
            db = json.loads(pb.stdout)

            if apfs_cloned:
                self.assertEqual(d1["estimated_reclaim_bytes"], 0)
                self.assertGreaterEqual(d1["estimated_shared_clone_bytes"], payload_size)
                self.assertTrue(d1["warnings"], "Expected APFS external clone warning when selecting one clone")
                # Selecting both credits the cloned extent ONCE (not 2x and not 0)
                self.assertEqual(db["estimated_shared_clone_bytes"], 0)
                self.assertGreaterEqual(db["estimated_reclaim_bytes"], payload_size)
                self.assertLess(db["estimated_reclaim_bytes"], 2 * payload_size)
                self.assertEqual(db["estimated_reclaim_bytes"], d1["estimated_logical_bytes"])

            # Apply without --approve-plan refuses with exit 2 and zero mutations
            no_approve = _run_cli(["apply", "--config", str(cfg), "--plan", str(plan_a_path), "--json"])
            self.assertEqual(no_approve.returncode, 2)
            self.assertEqual(json.loads(no_approve.stdout)["error"]["code"], "approval_required")
            self.assertTrue(copy_a.exists())

            # Apply with wrong --approve-plan hash refuses with exit 2 and zero mutations
            bad_approve = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_a_path), "--approve-plan", "0" * 64, "--json"]
            )
            self.assertEqual(bad_approve.returncode, 2)
            self.assertEqual(json.loads(bad_approve.stdout)["error"]["code"], "plan_hash_mismatch")
            self.assertTrue(copy_a.exists())

            # Tampering with plan file fails closed even with original hash
            tampered_path = root / "plan-tampered.json"
            tampered_data = json.loads(plan_a_path.read_text(encoding="utf-8"))
            tampered_data["actions"][0]["path"] = str(copy_b.resolve())
            tampered_path.write_text(json.dumps(tampered_data), encoding="utf-8")
            tamper_res = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(tampered_path), "--approve-plan", d1["plan_hash"], "--json"]
            )
            self.assertEqual(tamper_res.returncode, 2)
            self.assertEqual(json.loads(tamper_res.stdout)["error"]["code"], "plan_tampered")
            self.assertTrue(copy_a.exists())
            self.assertTrue(copy_b.exists())

            # Approved apply removes both copies cleanly
            ok_apply = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_both_path), "--approve-plan", db["plan_hash"], "--json"]
            )
            self.assertEqual(ok_apply.returncode, 0, msg=ok_apply.stdout + ok_apply.stderr)
            ap_data = json.loads(ok_apply.stdout)
            self.assertTrue(ap_data["ok"])
            self.assertEqual(ap_data["summary"]["applied"], 2)
            self.assertFalse(copy_a.exists())
            self.assertFalse(copy_b.exists())

    def test_ac02_toctou_fail_closed_live_dirty_and_symlink_escape(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            outside_victim = root / "outside-victim"
            outside_victim.mkdir(parents=True)
            victim_file = outside_victim / "precious.txt"
            victim_file.write_text("DO NOT DELETE\n", encoding="utf-8")

            repo = repos_root / "app"
            _init_repo(repo)

            wt_becomes_live = wt_root / "wt-becomes-live"
            wt_becomes_dirty = wt_root / "wt-becomes-dirty"
            _git(repo, "worktree", "add", "-b", "b-live", str(wt_becomes_live), "main")
            _git(repo, "worktree", "add", "-b", "b-dirty", str(wt_becomes_dirty), "main")

            orphan_symlink = make_stale_worktree(wt_root / "orphan-swap", repo)
            (orphan_symlink / "a.txt").write_text("swap me\n", encoding="utf-8")

            orphan_safe = make_stale_worktree(wt_root / "orphan-safe", repo)
            (orphan_safe / "b.txt").write_text("safe to delete\n", encoding="utf-8")

            _backdate_tree(root, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_root)],
                    "worktree_roots": [str(wt_root)],
                    "snapshot_dir": str(root / "snaps"),
                    "thresholds": {"recent_activity_minutes": 60, "idle_build_days": 7},
                },
            )

            plan_path = root / "toctou-plan.json"
            p = _run_cli(["plan", "--config", str(cfg), "--worktrees-only", "--out", str(plan_path), "--json"])
            self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
            plan_data = json.loads(p.stdout)
            self.assertEqual(len(plan_data["actions"]), 4)

            # Mutate targets AFTER plan and BEFORE apply:
            # 1. wt_becomes_dirty gets an untracked file (backdated so we also prove git-dirty check fires directly)
            (wt_becomes_dirty / "new_untracked.txt").write_text("dirty!\n", encoding="utf-8")
            _backdate_tree(wt_becomes_dirty, days_ago=10)

            # 2. orphan_symlink is swapped with a symlink escaping watched root to outside_victim
            shutil.rmtree(orphan_symlink)
            os.symlink(outside_victim, orphan_symlink)

            # 3. wt_becomes_live acquires an active subprocess CWD
            holder = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                cwd=str(wt_becomes_live),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                time.sleep(0.15)
                ap = _run_cli(
                    ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan_data["plan_hash"], "--json"]
                )
            finally:
                holder.kill()
                holder.wait(timeout=5)

            self.assertEqual(ap.returncode, 1, msg=ap.stdout + ap.stderr)
            res = json.loads(ap.stdout)
            self.assertFalse(res["ok"])
            self.assertEqual(res["summary"]["applied"], 1)
            self.assertEqual(res["summary"]["blocked"], 3)

            by_path = {r["path"]: r for r in res["results"]}

            live_row = by_path[str(wt_becomes_live.resolve())]
            self.assertEqual(live_row["status"], "blocked")
            self.assertIn("live_protected", live_row["blocking_preconditions"])
            self.assertIn("active-process-cwd", live_row["blocking_preconditions"])
            self.assertTrue(wt_becomes_live.is_dir())

            dirty_row = by_path[str(wt_becomes_dirty.resolve())]
            self.assertEqual(dirty_row["status"], "blocked")
            self.assertIn("worktree_became_dirty", dirty_row["blocking_preconditions"])
            self.assertTrue(wt_becomes_dirty.is_dir())
            self.assertTrue((wt_becomes_dirty / "new_untracked.txt").is_file())

            sym_key = str((wt_root / "orphan-swap").parent.resolve() / "orphan-swap")
            sym_row = by_path[sym_key]
            self.assertEqual(sym_row["status"], "blocked")
            self.assertIn("symlink_escape", sym_row["blocking_preconditions"])
            self.assertTrue(victim_file.is_file(), "Outside symlink target must remain completely untouched!")
            self.assertTrue(orphan_symlink.is_symlink())

            safe_row = by_path[str(orphan_safe.resolve())]
            self.assertEqual(safe_row["status"], "applied")
            self.assertFalse(orphan_safe.exists())

    def test_ac03_hard_refusals_live_bounded_cache_and_dirty_unmerged(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            cache_dir = root / "caches" / "ccache"
            cache_dir.mkdir(parents=True)
            (cache_dir / "obj.bin").write_bytes(b"C" * 8192)

            repo = repos_root / "svc"
            _init_repo(repo)

            wt_locked = wt_root / "wt-locked"
            wt_dirty = wt_root / "wt-dirty"
            wt_unmerged = wt_root / "wt-unmerged"
            _git(repo, "worktree", "add", "-b", "b-lock", str(wt_locked), "main")
            _git(repo, "worktree", "lock", str(wt_locked), "--reason", "in use")

            _git(repo, "worktree", "add", "-b", "b-dirty", str(wt_dirty), "main")
            (wt_dirty / "README.md").write_text("edited\n", encoding="utf-8")

            _git(repo, "worktree", "add", "-b", "b-unmerged", str(wt_unmerged), "main")
            (wt_unmerged / "feat.txt").write_text("ahead\n", encoding="utf-8")
            _git(wt_unmerged, "add", "feat.txt")
            _git(wt_unmerged, "commit", "-m", "unmerged work")

            _backdate_tree(root, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_root)],
                    "worktree_roots": [str(wt_root)],
                    "bounded_caches": [{"name": "ccache", "path": str(cache_dir), "budget_bytes": 4096}],
                    "snapshot_dir": str(root / "snaps"),
                },
            )

            scan_data = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            by_path = {(it["category"], it["path"]): it for it in scan_data["items"]}
            id_locked = by_path[("worktree", str(wt_locked.resolve()))]["id"]
            id_cache = by_path[("bounded-cache", str(cache_dir.resolve()))]["id"]
            id_dirty = by_path[("worktree", str(wt_dirty.resolve()))]["id"]
            id_unmerged = by_path[("worktree", str(wt_unmerged.resolve()))]["id"]

            # 1. live-protected hard refused (no override)
            out_ref = root / "should-not-exist.json"
            r_live = _run_cli(["plan", "--config", str(cfg), "--items", id_locked, "--out", str(out_ref), "--json"])
            self.assertEqual(r_live.returncode, 2)
            self.assertEqual(json.loads(r_live.stdout)["refusals"][0]["code"], "live_protected_refused")
            self.assertFalse(out_ref.exists())

            # 2. bounded-cache hard refused
            r_cache = _run_cli(["plan", "--config", str(cfg), "--items", id_cache, "--out", str(out_ref), "--json"])
            self.assertEqual(r_cache.returncode, 2)
            self.assertEqual(json.loads(r_cache.stdout)["refusals"][0]["code"], "bounded_cache_refused")
            self.assertFalse(out_ref.exists())

            # 3. dirty and unmerged worktrees refused under ordinary --items
            r_dirty = _run_cli(["plan", "--config", str(cfg), "--items", id_dirty, "--json"])
            self.assertEqual(r_dirty.returncode, 2)
            self.assertEqual(json.loads(r_dirty.stdout)["refusals"][0]["code"], "dirty_or_unmerged_worktree_refused")

            r_unm = _run_cli(["plan", "--config", str(cfg), "--items", id_unmerged, "--json"])
            self.assertEqual(r_unm.returncode, 2)
            self.assertEqual(json.loads(r_unm.stdout)["refusals"][0]["code"], "dirty_or_unmerged_worktree_refused")

            # 4. Handcrafted plan targeting bounded-cache is STILL refused at apply time
            forged = {
                "ok": True,
                "schema": "disk-hygiene.plan.v1",
                "generated_at": "2026-12-07T00:00:00Z",
                "config_path": str(cfg.resolve()),
                "actions": [
                    {
                        "action_id": "act-001",
                        "action": "remove-dir",
                        "item_id": id_cache,
                        "category": "bounded-cache",
                        "classification": "bounded-cache",
                        "path": str(cache_dir.resolve()),
                        "repo_root": None,
                        "worktree_path": None,
                        "branch": None,
                        "delete_merged_branch": False,
                        "allow_dirty": False,
                        "strip_builds": False,
                        "target_identity": dh_plan.capture_target_identity(cache_dir.resolve()),
                        "preconditions": {"require_not_bounded_cache": True, "require_identity_match": True},
                        "estimated_bytes": {"reclaimable_bytes": 8192},
                    }
                ],
            }
            forged["plan_hash"] = dh_plan.compute_plan_hash(forged)
            forged_path = root / "forged.json"
            forged_path.write_text(json.dumps(forged), encoding="utf-8")
            ap_forged = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(forged_path), "--approve-plan", forged["plan_hash"], "--json"]
            )
            self.assertEqual(ap_forged.returncode, 1)
            forged_res = json.loads(ap_forged.stdout)
            self.assertEqual(forged_res["results"][0]["status"], "blocked")
            self.assertIn("bounded_cache_refused", forged_res["results"][0]["blocking_preconditions"])
            self.assertTrue((cache_dir / "obj.bin").is_file())

            # 5. Explicit per-item --allow-dirty removes dirty worktree when approved
            dirty_plan = root / "dirty-plan.json"
            p_dirty = _run_cli(["plan", "--config", str(cfg), "--allow-dirty", id_dirty, "--out", str(dirty_plan), "--json"])
            self.assertEqual(p_dirty.returncode, 0, msg=p_dirty.stdout + p_dirty.stderr)
            d_dirty = json.loads(p_dirty.stdout)
            ap_dirty = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(dirty_plan), "--approve-plan", d_dirty["plan_hash"], "--json"]
            )
            self.assertEqual(ap_dirty.returncode, 0, msg=ap_dirty.stdout + ap_dirty.stderr)
            self.assertFalse(wt_dirty.exists())
            self.assertTrue(wt_locked.exists())
            self.assertTrue(wt_unmerged.exists())

    def test_ac04_git_native_worktree_declutter_missing_tiny_and_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            repo = repos_root / "alpha"
            _init_repo(repo)

            # 1. MISSING prunable worktree
            wt_missing = wt_root / "wt-missing"
            _git(repo, "worktree", "add", "-b", "b-missing", str(wt_missing), "main")
            shutil.rmtree(wt_missing)

            # 2. Tiny clean merged worktree (0 extra bytes)
            wt_tiny = wt_root / "wt-tiny-merged"
            _git(repo, "worktree", "add", "-b", "b-tiny-merged", str(wt_tiny), "main")

            # 3. Stale unregistered worktree dir
            orphan = make_stale_worktree(wt_root / "orphan-leftover", repo)
            (orphan / "notes.txt").write_text("orphan\n", encoding="utf-8")

            # 4. Locked live worktree + dirty unselected worktree (must remain untouched)
            wt_locked = wt_root / "wt-locked"
            _git(repo, "worktree", "add", "-b", "b-locked", str(wt_locked), "main")
            _git(repo, "worktree", "lock", str(wt_locked))

            wt_dirty = wt_root / "wt-dirty-keep"
            _git(repo, "worktree", "add", "-b", "b-dirty-keep", str(wt_dirty), "main")
            (wt_dirty / "README.md").write_text("keep me\n", encoding="utf-8")

            _backdate_tree(root, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_root)],
                    "worktree_roots": [str(wt_root)],
                    "snapshot_dir": str(root / "snaps"),
                },
            )

            plan_path = root / "declutter-plan.json"
            p = _run_cli(
                [
                    "plan",
                    "--config",
                    str(cfg),
                    "--worktrees-only",
                    "--delete-merged-branches",
                    "--out",
                    str(plan_path),
                    "--json",
                ]
            )
            self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
            plan_data = json.loads(p.stdout)
            action_types = [a["action"] for a in plan_data["actions"]]
            self.assertEqual(action_types, ["git-worktree-prune", "git-worktree-remove", "remove-dir"])

            ap = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan_data["plan_hash"], "--json"]
            )
            self.assertEqual(ap.returncode, 0, msg=ap.stdout + ap.stderr)
            res = json.loads(ap.stdout)
            self.assertTrue(res["ok"])
            self.assertEqual(res["summary"]["applied"], 3)

            # Verify Git worktree list no longer has missing or tiny worktrees, while main/locked/dirty remain
            wt_list = _git(repo, "worktree", "list", "--porcelain").stdout
            self.assertNotIn(str(wt_missing.resolve()), wt_list)
            self.assertNotIn(str(wt_tiny.resolve()), wt_list)
            self.assertIn(str(wt_locked.resolve()), wt_list)
            self.assertIn(str(wt_dirty.resolve()), wt_list)

            # Merged branch safely deleted via git branch -d
            branches = _git(repo, "branch", "--list").stdout
            self.assertNotIn("b-tiny-merged", branches)
            self.assertIn("b-dirty-keep", branches)

            # Orphan removed, protected/unselected intact
            self.assertFalse(orphan.exists())
            self.assertTrue(wt_locked.is_dir())
            self.assertTrue(wt_dirty.is_dir())

    def test_ac05_compact_salvage_excludes_builds_and_reclassifies_after_ttl(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            salvage_root = root / "salvage"
            repo = repos_root / "engine"
            _init_repo(repo)

            wt_dirty_unm = wt_root / "wt-salvage-me"
            _git(repo, "worktree", "add", "-b", "feat-salvage", str(wt_dirty_unm), "main")

            # Unmerged commit
            (wt_dirty_unm / "feature.py").write_text("print('unmerged')\n", encoding="utf-8")
            _git(wt_dirty_unm, "add", "feature.py")
            _git(wt_dirty_unm, "commit", "-m", "unmerged feature commit")

            # Tracked modification
            (wt_dirty_unm / "README.md").write_text("hello modified tracked\n", encoding="utf-8")

            # Non-ignored untracked file
            (wt_dirty_unm / "notes.txt").write_text("important untracked notes\n", encoding="utf-8")

            # Ignored heavy build output (MUST be excluded from salvage!)
            build_dir = wt_dirty_unm / "build"
            build_dir.mkdir()
            (build_dir / "huge.o").write_bytes(b"O" * (256 * 1024))

            _backdate_tree(root, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_root)],
                    "worktree_roots": [str(wt_root)],
                    "salvage_root": str(salvage_root),
                    "snapshot_dir": str(root / "snaps"),
                    "thresholds": {"salvage_ttl_days": 14, "recent_activity_minutes": 60},
                },
            )

            scan_before = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            wt_item = next(it for it in scan_before["items"] if it["path"] == str(wt_dirty_unm.resolve()))
            self.assertEqual(wt_item["classification"], "needs-triage")

            plan_path = root / "salvage-plan.json"
            p = _run_cli(
                ["plan", "--config", str(cfg), "--salvage-worktrees", wt_item["id"], "--out", str(plan_path), "--json"]
            )
            self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
            plan_data = json.loads(p.stdout)
            self.assertEqual(plan_data["actions"][0]["action"], "salvage-and-remove-worktree")

            ap = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan_data["plan_hash"], "--json"]
            )
            self.assertEqual(ap.returncode, 0, msg=ap.stdout + ap.stderr)
            ap_data = json.loads(ap.stdout)
            self.assertTrue(ap_data["ok"])
            self.assertFalse(wt_dirty_unm.exists())

            salvage_dir = Path(ap_data["results"][0]["salvage"]["salvage_dir"])
            manifest_path = salvage_dir / "manifest.json"
            self.assertTrue(manifest_path.is_file())
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["schema"], "disk-hygiene.salvage-manifest.v1")
            self.assertEqual(manifest["branch"], "feat-salvage")
            self.assertEqual(manifest["ttl_days"], 14)

            # Verify every artifact checksum matches disk
            for rel_name in ("commits.bundle", "working-tree.patch", "untracked.tar.gz"):
                self.assertIn(rel_name, manifest["artifacts"])
                art_path = salvage_dir / rel_name
                self.assertTrue(art_path.is_file())
                self.assertEqual(_sha256(art_path), manifest["artifacts"][rel_name]["sha256"])

            # Verify commits.bundle passes git bundle verify
            _git(repo, "bundle", "verify", str(salvage_dir / "commits.bundle"))

            # Verify patch captures tracked modification
            patch_text = (salvage_dir / "working-tree.patch").read_text(encoding="utf-8")
            self.assertIn("hello modified tracked", patch_text)

            # Verify untracked.tar.gz includes notes.txt and EXCLUDES ignored build/huge.o
            with tarfile.open(salvage_dir / "untracked.tar.gz", "r:gz") as tf:
                names = tf.getnames()
            self.assertIn("notes.txt", names)
            self.assertFalse(any("build" in n or "huge.o" in n for n in names))

            # Active salvage is initially needs-triage
            scan_active = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            salv_item = next(it for it in scan_active["items"] if it["path"] == str(salvage_dir.resolve()))
            self.assertEqual(salv_item["classification"], "needs-triage")
            self.assertIn("active-salvage", salv_item["reason_codes"])

            # Simulate TTL expiry by backdating expires_at in manifest.json
            manifest["expires_at"] = (datetime.now(timezone.utc) - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
            manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

            scan_exp = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            salv_exp = next(it for it in scan_exp["items"] if it["path"] == str(salvage_dir.resolve()))
            self.assertEqual(salv_exp["classification"], "durable-reclaimable")
            self.assertIn("expired-salvage", salv_exp["reason_codes"])

            # Reap expired salvage via plan --expired-salvage + apply
            reap_plan = root / "reap-plan.json"
            pr = _run_cli(["plan", "--config", str(cfg), "--expired-salvage", "--out", str(reap_plan), "--json"])
            self.assertEqual(pr.returncode, 0, msg=pr.stdout + pr.stderr)
            pr_data = json.loads(pr.stdout)
            self.assertEqual(pr_data["actions"][0]["action"], "reap-expired-salvage")

            apr = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(reap_plan), "--approve-plan", pr_data["plan_hash"], "--json"]
            )
            self.assertEqual(apr.returncode, 0, msg=apr.stdout + apr.stderr)
            self.assertFalse(salvage_dir.exists())


if __name__ == "__main__":
    unittest.main()
