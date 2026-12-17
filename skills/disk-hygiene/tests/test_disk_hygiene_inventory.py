"""Offline disposable-fixture tests for skills/disk-hygiene (RFC-ASK-0025 AC01–AC07)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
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
import dh_apfs  # noqa: E402
import dh_liveness  # noqa: E402


def _run_cli(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None, script: Path = CLI_SCRIPT):
    full_env = isolated_env()
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, "-B", str(script), *args],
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


def _init_repo(repo: Path, *, origin_url: str | None = None) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    _git(repo, "init", "-b", "main")
    (repo / ".gitignore").write_text("build/\n", encoding="utf-8")
    (repo / "README.md").write_text("hello\n", encoding="utf-8")
    _git(repo, "add", ".gitignore", "README.md")
    _git(repo, "commit", "-m", "initial commit")
    if origin_url:
        _git(repo, "remote", "add", "origin", origin_url)


def _backdate_tree(root: Path, days_ago: float = 15.0) -> None:
    old = time.time() - days_ago * 86400.0
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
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


def _tree_digest(root: Path) -> dict[str, tuple[str, int]]:
    snap: dict[str, tuple[str, int]] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and not p.is_symlink():
            rel = str(p.relative_to(root))
            st = p.stat()
            snap[rel] = (hashlib.sha256(p.read_bytes()).hexdigest(), int(st.st_mtime_ns))
    return snap


def _write_config(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(isolate_config(data, path), indent=2) + "\n", encoding="utf-8")
    return path


class TestDiskHygieneInventory(unittest.TestCase):
    def test_ac01_config_missing_init_and_readonly_scan(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            missing_cfg = root / "absent" / "config.json"

            # Missing config fails closed and writes nothing
            proc = _run_cli(["scan", "--config", str(missing_cfg), "--json"])
            self.assertEqual(proc.returncode, 2)
            err = json.loads(proc.stdout)
            self.assertFalse(err["ok"])
            self.assertEqual(err["error"]["code"], "config_missing")
            self.assertFalse(missing_cfg.parent.exists())

            # init-config --dry-run prints template without writing
            dry = _run_cli(["init-config", "--dry-run", "--config", str(missing_cfg)])
            self.assertEqual(dry.returncode, 0)
            dry_json = json.loads(dry.stdout)
            self.assertTrue(dry_json["ok"])
            self.assertFalse(dry_json["written"])
            self.assertEqual(dry_json["template"]["schema"], "disk-hygiene.config.v1")
            self.assertFalse(missing_cfg.exists())

            # init-config --write creates valid starter config
            written = _run_cli(["init-config", "--write", str(missing_cfg)])
            self.assertEqual(written.returncode, 0)
            self.assertTrue(missing_cfg.is_file())

            # Scan against fixture repo with optional per-project config is strictly read-only
            repos_root = root / "repos"
            repo = repos_root / "sample-app"
            _init_repo(repo)
            proj_cfg = repo / ".mask" / "skill-config" / "disk-hygiene" / "project.json"
            proj_cfg.parent.mkdir(parents=True, exist_ok=True)
            proj_cfg.write_text(
                json.dumps(
                    {
                        "schema": "disk-hygiene.project.v1",
                        "build_dirs": ["build"],
                        "shareable_cache_patterns": ["build/.cpm-cache"],
                    }
                ),
                encoding="utf-8",
            )
            _backdate_tree(repos_root, days_ago=10)

            cfg = _write_config(
                root / "personal.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_root)],
                    "worktree_roots": [],
                    "salvage_root": str(root / "state" / "salvage"),
                    "snapshot_dir": str(root / "state" / "snapshots"),
                },
            )
            before = _tree_digest(repos_root)
            scan = _run_cli(["scan", "--no-snapshot", "--json"], env={"DISK_HYGIENE_CONFIG": str(cfg)})
            self.assertEqual(scan.returncode, 0, msg=scan.stdout + scan.stderr)
            report = json.loads(scan.stdout)
            self.assertTrue(report["ok"])
            self.assertEqual(report["schema"], "disk-hygiene.scan.v1")
            self.assertIsNone(report["snapshot_saved"])
            self.assertEqual(_tree_digest(repos_root), before)

            # Text output renders cleanly without errors
            text_res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--text"])
            self.assertEqual(text_res.returncode, 0, msg=text_res.stdout + text_res.stderr)
            self.assertIn("Disk Hygiene Scan", text_res.stdout)

            # Malformed per-project config fails closed
            proj_cfg.write_text("{broken json", encoding="utf-8")
            bad_proj = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
            self.assertEqual(bad_proj.returncode, 2)
            bad_err = json.loads(bad_proj.stdout)
            self.assertEqual(bad_err["error"]["code"], "invalid_project_config")

            # Credentials in cold_archive fail closed
            cred_cfg = _write_config(
                root / "cred.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [],
                    "cold_archive": {
                        "backend": "rsync-ssh",
                        "target": "host:/archive",
                        "password": "nope",
                    },
                },
            )
            cred_res = _run_cli(["scan", "--config", str(cred_cfg), "--no-snapshot", "--json"])
            self.assertEqual(cred_res.returncode, 2)
            self.assertEqual(json.loads(cred_res.stdout)["error"]["code"], "invalid_config")

    def test_ac02_apfs_clone_aware_and_portable_fallback_sizing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            parent = root / "clones"
            dir_a = parent / "copy-a"
            dir_b = parent / "copy-b"
            dir_a.mkdir(parents=True)
            dir_b.mkdir(parents=True)

            payload_size = 2 * 1024 * 1024  # 2 MiB
            src_file = dir_a / "blob.bin"
            src_file.write_bytes(b"A" * payload_size)

            # Verify fallback mode works deterministically on any OS
            fb = dh_apfs.measure_path(dir_a, allow_apfs=False)
            self.assertEqual(fb.sizing_mode, "posix-blocks")
            self.assertGreaterEqual(fb.logical_bytes, payload_size)
            self.assertEqual(fb.reclaimable_bytes, fb.logical_bytes)

            if sys.platform != "darwin":
                return

            clone_proc = subprocess.run(
                ["cp", "-c", str(src_file), str(dir_b / "blob.bin")],
                capture_output=True,
                text=True,
                check=False,
            )
            if clone_proc.returncode != 0:
                self.skipTest(f"APFS cp -c unavailable on temp volume: {clone_proc.stderr}")

            rep_a = dh_apfs.measure_path(dir_a)
            rep_b = dh_apfs.measure_path(dir_b)
            rep_both = dh_apfs.measure_path(parent)

            self.assertEqual(rep_a.sizing_mode, "apfs-clone-aware")
            self.assertGreaterEqual(rep_a.logical_bytes, payload_size)
            self.assertEqual(rep_a.private_bytes, 0)
            self.assertEqual(rep_a.reclaimable_bytes, 0)
            self.assertGreaterEqual(rep_a.shared_clone_bytes, payload_size)

            self.assertEqual(rep_b.private_bytes, 0)
            self.assertEqual(rep_b.reclaimable_bytes, 0)
            self.assertGreaterEqual(rep_b.shared_clone_bytes, payload_size)

            # Combined parent contains both clones (count == refcnt == 2): credits extent exactly once!
            self.assertGreaterEqual(rep_both.logical_bytes, 2 * payload_size)
            self.assertEqual(rep_both.private_bytes, 0)
            self.assertEqual(rep_both.shared_clone_bytes, 0)
            self.assertEqual(rep_both.reclaimable_bytes, rep_a.logical_bytes)

            # Also verify via CLI scan on staging dirs
            _backdate_tree(parent, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(parent / "copy-*")],
                    "snapshot_dir": str(root / "snaps"),
                },
            )
            res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            data = json.loads(res.stdout)
            by_path = {it["path"]: it for it in data["items"]}
            self.assertEqual(by_path[str(dir_a.resolve())]["private_bytes"], 0)
            self.assertEqual(by_path[str(dir_a.resolve())]["reclaimable_bytes"], 0)
            self.assertEqual(by_path[str(dir_b.resolve())]["reclaimable_bytes"], 0)

    def test_ac03_liveness_protection_cwd_lock_grace_and_degraded(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            repo = repos_root / "app"
            _init_repo(repo)

            wt_live = wt_root / "wt-live-cwd"
            wt_locked = wt_root / "wt-locked"
            _git(repo, "worktree", "add", "-b", "feat-live", str(wt_live), "main")
            _git(repo, "worktree", "add", "-b", "feat-locked", str(wt_locked), "main")
            _git(repo, "worktree", "lock", str(wt_locked), "--reason", "active build")

            # Add an old ignored build dir inside wt_live to verify descendant CWD protection
            live_wt_build = wt_live / "build"
            live_wt_build.mkdir()
            (live_wt_build / "out.o").write_bytes(b"L" * 4096)

            # Backdate everything except a freshly touched build dir inside main
            _backdate_tree(root, days_ago=10)
            fresh_build = repo / "build"
            fresh_build.mkdir()
            (fresh_build / "obj.o").write_bytes(b"0" * 4096)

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

            # Hold a real subprocess whose CWD is wt_live
            holder = subprocess.Popen(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                cwd=str(wt_live),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                # Give OS a moment so lsof observes the child's CWD reliably
                time.sleep(0.15)
                res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
                self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
                data = json.loads(res.stdout)
            finally:
                holder.kill()
                holder.wait(timeout=5)

            items_by_path = {(it["category"], it["path"]): it for it in data["items"]}
            live_item = items_by_path[("worktree", str(wt_live.resolve()))]
            self.assertEqual(live_item["classification"], "live-protected")
            self.assertIn("active-process-cwd", live_item["reason_codes"])

            live_build_item = items_by_path[("build-dir", str(live_wt_build.resolve()))]
            self.assertEqual(live_build_item["classification"], "live-protected")
            self.assertIn("active-process-cwd", live_build_item["reason_codes"])

            locked_item = items_by_path[("worktree", str(wt_locked.resolve()))]
            self.assertEqual(locked_item["classification"], "live-protected")
            self.assertIn("git-worktree-locked", locked_item["reason_codes"])

            fresh_item = items_by_path[("build-dir", str(fresh_build.resolve()))]
            self.assertEqual(fresh_item["classification"], "live-protected")
            self.assertIn("recent-activity-grace-window", fresh_item["reason_codes"])

            durable_paths = {it["path"] for it in data["items"] if it["classification"] == "durable-reclaimable"}
            self.assertNotIn(str(wt_live.resolve()), durable_paths)
            self.assertNotIn(str(wt_locked.resolve()), durable_paths)
            self.assertNotIn(str(fresh_build.resolve()), durable_paths)

            # Missing lsof reports liveness_degraded=True with explicit warning
            degraded = dh_liveness.collect_liveness(lsof_bin=str(root / "missing-lsof"))
            self.assertTrue(degraded.liveness_degraded)
            self.assertTrue(degraded.warnings)

    def test_ac04_size_independent_worktrees_and_orphans(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            repo = repos_root / "alpha"
            _init_repo(repo)

            # 1. Tiny/empty MERGED, CLEAN worktree (remove tracked files? keep tiny repo at 0 extra bytes)
            wt_tiny = wt_root / "wt-tiny-merged"
            _git(repo, "worktree", "add", "-b", "done-tiny", str(wt_tiny), "main")

            # 2. MISSING prunable worktree
            wt_missing = wt_root / "wt-missing"
            _git(repo, "worktree", "add", "-b", "gone-branch", str(wt_missing), "main")
            shutil.rmtree(wt_missing)

            # 3. Unmerged worktree (1 commit ahead)
            wt_unmerged = wt_root / "wt-unmerged"
            _git(repo, "worktree", "add", "-b", "wip-unmerged", str(wt_unmerged), "main")
            (wt_unmerged / "feature.txt").write_text("unmerged work\n", encoding="utf-8")
            _git(wt_unmerged, "add", "feature.txt")
            _git(wt_unmerged, "commit", "-m", "wip commit")

            # 4. Dirty worktree (modified + untracked)
            wt_dirty = wt_root / "wt-dirty"
            _git(repo, "worktree", "add", "-b", "wip-dirty", str(wt_dirty), "main")
            (wt_dirty / "README.md").write_text("modified\n", encoding="utf-8")
            (wt_dirty / "scratch.tmp").write_text("untracked\n", encoding="utf-8")

            # 5. Stale worktree whose registration is gone, inside configured worktree_roots
            orphan_dir = make_stale_worktree(wt_root / "stray-orphan-dir", repo)
            (orphan_dir / "leftover.txt").write_text("orphan\n", encoding="utf-8")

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

            res = _run_cli(["worktrees", "--config", str(cfg), "--json"])
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(data["schema"], "disk-hygiene.worktrees.v1")

            wts = {wt["path"]: wt for wt in data["worktrees"]}
            self.assertEqual(len(wts), 5)

            tiny_rec = wts[str(wt_tiny.resolve())]
            self.assertTrue(tiny_rec["merged_into_default"])
            self.assertEqual(tiny_rec["modified"], 0)
            self.assertEqual(tiny_rec["untracked"], 0)

            miss_rec = wts[str(wt_missing.resolve())]
            self.assertTrue(miss_rec["missing"])
            self.assertTrue(miss_rec["prunable"])

            unm_rec = wts[str(wt_unmerged.resolve())]
            self.assertFalse(unm_rec["merged_into_default"])
            self.assertEqual(unm_rec["ahead"], 1)

            dirty_rec = wts[str(wt_dirty.resolve())]
            self.assertEqual(dirty_rec["modified"], 1)
            self.assertEqual(dirty_rec["untracked"], 1)

            orphan_paths = {o["path"] for o in data["orphans"]}
            self.assertIn(str(orphan_dir.resolve()), orphan_paths)

    def test_ac05_semantic_classifier_series_salvage_archive_and_caches(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_a = root / "repos-a"
            repos_b = root / "repos-b"
            wt_root = root / "wts"
            staging = root / "staging"
            historical = root / "historical"
            salvage_root = root / "salvage"
            caches_root = root / "caches"
            logs_root = root / "agent-logs"

            # Two clones of the same origin URL across roots (duplicate-clone)
            origin = "https://example.invalid/org/widget.git"
            repo1 = repos_a / "widget"
            repo2 = repos_b / "widget-copy"
            _init_repo(repo1, origin_url=origin)
            _init_repo(repo2, origin_url=origin)

            # Idle build dir inside merged main checkout
            old_build = repo1 / "build"
            old_build.mkdir()
            (old_build / "app.o").write_bytes(b"B" * 65536)

            # Clean merged worktree + dirty worktree
            wt_clean = wt_root / "wt-clean"
            wt_dirty = wt_root / "wt-dirty"
            _git(repo1, "worktree", "add", "-b", "merged-clean", str(wt_clean), "main")
            _git(repo1, "worktree", "add", "-b", "dirty-wip", str(wt_dirty), "main")
            (wt_dirty / "README.md").write_text("dirty\n", encoding="utf-8")

            # Versioned series (-v001/-v002 and -R7/-R8)
            for name in ("release-v001", "release-v002", "pack-R7", "pack-R8"):
                d = staging / name
                d.mkdir(parents=True)
                (d / "artifact.bin").write_bytes(b"S" * 16384)

            # Cold historical directory
            hist_dir = historical / "session-dump-2026"
            hist_dir.mkdir(parents=True)
            (hist_dir / "log.jsonl").write_bytes(b"H" * 16384)

            # Salvage bundles: one expired, one active
            now = datetime.now(timezone.utc)
            exp_salvage = salvage_root / "salvage-expired"
            exp_salvage.mkdir(parents=True)
            (exp_salvage / "manifest.json").write_text(
                json.dumps({"expires_at": (now - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%SZ")}),
                encoding="utf-8",
            )
            act_salvage = salvage_root / "salvage-active"
            act_salvage.mkdir(parents=True)
            (act_salvage / "manifest.json").write_text(
                json.dumps({"expires_at": (now + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ")}),
                encoding="utf-8",
            )

            # Orphaned agent project log pointing to missing worktree
            orph_log = logs_root / "dead-wt-log"
            orph_log.mkdir(parents=True)
            (orph_log / "metadata.json").write_text(
                json.dumps({"worktree_path": str(root / "nonexistent-wt")}),
                encoding="utf-8",
            )

            # Bounded caches: one over budget, one uncapped
            cache_over = caches_root / "compiler-cache"
            cache_over.mkdir(parents=True)
            (cache_over / "c.bin").write_bytes(b"C" * 100000)
            cache_uncapped = caches_root / "pkg-cache"
            cache_uncapped.mkdir(parents=True)
            (cache_uncapped / "p.bin").write_bytes(b"P" * 50000)

            _backdate_tree(root, days_ago=15)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos_a), str(repos_b)],
                    "worktree_roots": [str(wt_root)],
                    "staging_globs": [str(staging / "*")],
                    "historical_globs": [str(historical / "*")],
                    "agent_log_roots": [str(logs_root)],
                    "salvage_root": str(salvage_root),
                    "snapshot_dir": str(root / "snaps"),
                    "cold_archive": {
                        "backend": "mounted-path",
                        "target": str(root / "cold-mount"),
                    },
                    "bounded_caches": [
                        {"name": "compiler-cache", "path": str(cache_over), "budget_bytes": 10000},
                        {"name": "pkg-cache", "path": str(cache_uncapped), "budget_bytes": None},
                    ],
                },
            )

            res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            data = json.loads(res.stdout)

            by_key = {(it["category"], it["path"]): it for it in data["items"]}

            # Durable reclaimables
            self.assertEqual(by_key[("worktree", str(wt_clean.resolve()))]["classification"], "durable-reclaimable")
            self.assertEqual(by_key[("build-dir", str(old_build.resolve()))]["classification"], "durable-reclaimable")
            self.assertEqual(by_key[("salvage-bundle", str(exp_salvage.resolve()))]["classification"], "durable-reclaimable")
            self.assertEqual(by_key[("versioned-series", str((staging / "release-v001").resolve()))]["classification"], "durable-reclaimable")
            self.assertEqual(by_key[("versioned-series", str((staging / "pack-R7").resolve()))]["classification"], "durable-reclaimable")
            self.assertEqual(by_key[("agent-log", str(orph_log.resolve()))]["classification"], "durable-reclaimable")

            # Latest series members are NOT durable-reclaimable
            self.assertNotEqual(by_key[("staging-dir", str((staging / "release-v002").resolve()))]["classification"], "durable-reclaimable")
            self.assertNotEqual(by_key[("staging-dir", str((staging / "pack-R8").resolve()))]["classification"], "durable-reclaimable")

            # Needs-triage + archive_recommended
            self.assertEqual(by_key[("worktree", str(wt_dirty.resolve()))]["classification"], "needs-triage")
            self.assertEqual(by_key[("duplicate-clone", str(repo1.resolve()))]["classification"], "needs-triage")
            self.assertEqual(by_key[("duplicate-clone", str(repo2.resolve()))]["classification"], "needs-triage")
            hist_item = by_key[("historical-artifact", str(hist_dir.resolve()))]
            self.assertEqual(hist_item["classification"], "needs-triage")
            self.assertTrue(hist_item["archive_recommended"])
            act_item = by_key[("salvage-bundle", str(act_salvage.resolve()))]
            self.assertEqual(act_item["classification"], "needs-triage")
            self.assertTrue(act_item["archive_recommended"])

            # Bounded caches never durable-reclaimable, carry cap advice
            over_item = by_key[("bounded-cache", str(cache_over.resolve()))]
            self.assertEqual(over_item["classification"], "bounded-cache")
            self.assertTrue(over_item["details"]["over_budget"])
            self.assertIn("cap_advice", over_item["details"])
            self.assertTrue(over_item["details"]["cap_advice"])

            uncap_item = by_key[("bounded-cache", str(cache_uncapped.resolve()))]
            self.assertEqual(uncap_item["classification"], "bounded-cache")
            self.assertTrue(uncap_item["details"]["uncapped"])
            self.assertTrue(uncap_item["details"]["cap_advice"])

    def test_ac06_structural_multiplier_duplicate_worktree_cache(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos_root = root / "repos"
            wt_root = root / "wts"
            repo = repos_root / "engine"
            _init_repo(repo)

            proj_cfg = repo / ".mask" / "skill-config" / "disk-hygiene" / "project.json"
            proj_cfg.parent.mkdir(parents=True, exist_ok=True)
            proj_cfg.write_text(
                json.dumps(
                    {
                        "schema": "disk-hygiene.project.v1",
                        "shareable_cache_patterns": ["build/.cpm-cache"],
                        "duplicate_cache_threshold_bytes": 65536,
                    }
                ),
                encoding="utf-8",
            )

            wt2 = wt_root / "engine-wt2"
            _git(repo, "worktree", "add", "-b", "feat-2", str(wt2), "main")

            for base, fill in ((repo, b"1"), (wt2, b"2")):
                cache_dir = base / "build" / ".cpm-cache"
                cache_dir.mkdir(parents=True, exist_ok=True)
                (cache_dir / "dep.tar").write_bytes(fill * (128 * 1024))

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
            res = _run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"])
            self.assertEqual(res.returncode, 0, msg=res.stdout + res.stderr)
            data = json.loads(res.stdout)

            dup_findings = [f for f in data["structural_findings"] if f["kind"] == "duplicated-worktree-cache"]
            self.assertEqual(len(dup_findings), 1)
            f = dup_findings[0]
            self.assertEqual(f["pattern"], "build/.cpm-cache")
            self.assertEqual(f["worktree_count"], 2)
            self.assertGreaterEqual(f["wasted_bytes"], 128 * 1024)

    def test_ac07_snapshot_growth_deltas_and_two_symlinked_consumers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            consumer_a = root / "consumer-a"
            consumer_b = root / "consumer-b"

            # Set up two distinct consumers each linking skills/disk-hygiene via MASK-style symlink
            for consumer, repo_name in ((consumer_a, "repo-a"), (consumer_b, "repo-b")):
                link_parent = consumer / ".agents" / "skills"
                link_parent.mkdir(parents=True)
                os.symlink(SKILL_DIR, link_parent / "disk-hygiene")
                _init_repo(consumer / "repos" / repo_name)
                _backdate_tree(consumer / "repos", days_ago=10)
                _write_config(
                    consumer / "config.json",
                    {
                        "schema": "disk-hygiene.config.v1",
                        "repo_roots": [str(consumer / "repos")],
                        "worktree_roots": [str(consumer / "wts")],
                        "salvage_root": str(consumer / "state" / "salvage"),
                        "snapshot_dir": str(consumer / "state" / "snapshots"),
                        "thresholds": {"idle_build_days": 0, "recent_activity_minutes": 0},
                    },
                )

            skill_before = _tree_digest(SKILL_DIR)

            # Consumer A scan 1 (baseline snapshot)
            linked_cli_a = consumer_a / ".agents" / "skills" / "disk-hygiene" / "scripts" / "disk_hygiene.py"
            s1 = _run_cli(
                ["scan", "--config", str(consumer_a / "config.json"), "--save-snapshot", "--json"],
                cwd=consumer_a,
                script=linked_cli_a,
            )
            self.assertEqual(s1.returncode, 0, msg=s1.stdout + s1.stderr)
            d1 = json.loads(s1.stdout)
            self.assertFalse(d1["deltas"]["has_prior"])
            self.assertIsNotNone(d1["snapshot_saved"])
            self.assertTrue(Path(d1["snapshot_saved"]).is_file())

            # Inject a 512 KiB growth event into consumer A's watched repo build dir
            growth_bytes = 512 * 1024
            build_dir = consumer_a / "repos" / "repo-a" / "build"
            build_dir.mkdir(parents=True, exist_ok=True)
            (build_dir / "leak.bin").write_bytes(b"G" * growth_bytes)

            # Consumer A scan 2 computes accurate positive growth delta (including --since)
            s2 = _run_cli(
                ["scan", "--config", str(consumer_a / "config.json"), "--save-snapshot", "--since", "24h", "--json"],
                cwd=consumer_a,
                script=linked_cli_a,
            )
            self.assertEqual(s2.returncode, 0, msg=s2.stdout + s2.stderr)
            d2 = json.loads(s2.stdout)
            self.assertTrue(d2["deltas"]["has_prior"])
            self.assertIsNotNone(d2["deltas"]["since"])
            prev = d2["deltas"]["previous"]
            repo_root_a_key = str((consumer_a / "repos").resolve())
            self.assertGreaterEqual(prev["root_deltas"][repo_root_a_key], growth_bytes)
            self.assertGreaterEqual(prev["category_deltas"]["durable-reclaimable"], growth_bytes)

            # Consumer B resolves independently through its own symlink with zero leakage from A
            linked_cli_b = consumer_b / ".agents" / "skills" / "disk-hygiene" / "scripts" / "disk_hygiene.py"
            sb = _run_cli(
                ["scan", "--config", str(consumer_b / "config.json"), "--save-snapshot", "--json"],
                cwd=consumer_b,
                script=linked_cli_b,
            )
            self.assertEqual(sb.returncode, 0, msg=sb.stdout + sb.stderr)
            db = json.loads(sb.stdout)
            self.assertFalse(db["deltas"]["has_prior"])
            self.assertEqual([w["repo"] for w in db["worktrees"]], ["repo-b"])
            self.assertNotIn(repo_root_a_key, db["root_totals"])

            # Verify shared skill directory remained untouched (zero leakage into skill)
            self.assertEqual(_tree_digest(SKILL_DIR), skill_before)


if __name__ == "__main__":
    unittest.main()
