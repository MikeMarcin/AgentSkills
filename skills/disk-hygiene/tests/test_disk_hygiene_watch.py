"""Offline disposable-fixture tests for skills/disk-hygiene watch & schedule (RFC-ASK-0026 AC07–AC08)."""
from __future__ import annotations

from datetime import timedelta
import hashlib
import json
import os
from pathlib import Path
import plistlib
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

from fixture_isolation import isolate_config, isolated_env  # noqa: E402
import dh_snapshots  # noqa: E402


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


class TestDiskHygieneWatch(unittest.TestCase):
    def test_ac07_healthy_baseline_and_zero_workspace_mutations(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos = root / "repos"
            state = root / "state"
            repo = repos / "sample-app"
            _init_repo(repo)
            _backdate_tree(repos, days_ago=10)

            cfg = _write_config(
                root / "config.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos)],
                    "salvage_root": str(state / "salvage"),
                    "snapshot_dir": str(state / "snapshots"),
                    "thresholds": {"recent_activity_minutes": 60, "idle_build_days": 7},
                    "watch": {
                        "min_free_gib": 0,
                        "min_free_percent": 0,
                        "max_daily_growth_gib": 100,
                        "max_stale_worktrees": 5,
                        "quiet_window_hours": 6,
                    },
                },
            )

            before = _tree_digest(repos)
            proc = _run_cli(["watch", "--check", "--config", str(cfg), "--json"])
            self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
            after = _tree_digest(repos)
            self.assertEqual(before, after, "watch --check must never mutate watched roots")

            out = json.loads(proc.stdout)
            self.assertTrue(out["ok"])
            self.assertEqual(out["schema"], "disk-hygiene.watch-check.v1")
            self.assertFalse(out["alert"])
            self.assertFalse(out["alert_recorded"])
            self.assertFalse(out["suppressed_by_quiet_window"])
            self.assertEqual(out["triggered_rules"], [])
            self.assertEqual(out["suppressed_rules"], [])
            self.assertIsNone(out["alert_fingerprint"])
            self.assertIsNotNone(out["snapshot_saved"])
            self.assertTrue(Path(out["snapshot_saved"]).is_file())
            self.assertTrue(Path(out["state_path"]).is_file())
            self.assertFalse(Path(out["alerts_log_path"]).exists())

            text_proc = _run_cli(["watch", "--check", "--config", str(cfg), "--text"])
            self.assertEqual(text_proc.returncode, 0, text_proc.stderr)
            self.assertIn("HEALTHY", text_proc.stdout)

    def test_ac07_all_thresholds_trigger_quiet_window_and_ignore_flag(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos = root / "repos"
            wt_root = root / "worktrees"
            state = root / "state"
            repo = repos / "demo"
            _init_repo(repo)

            # Create 2 idle MERGED,CLEAN worktrees, 1 MISSING worktree, and 1 LOCKED (live-protected) worktree
            wt1 = wt_root / "wt-merged-1"
            wt2 = wt_root / "wt-merged-2"
            wt_missing = wt_root / "wt-missing"
            wt_locked = wt_root / "wt-locked"
            _git(repo, "worktree", "add", "-b", "done-1", str(wt1), "main")
            _git(repo, "worktree", "add", "-b", "done-2", str(wt2), "main")
            _git(repo, "worktree", "add", "-b", "gone-1", str(wt_missing), "main")
            _git(repo, "worktree", "add", "-b", "active-locked", str(wt_locked), "main")
            _git(repo, "worktree", "lock", str(wt_locked))
            shutil.rmtree(wt_missing)

            # Put an idle build directory inside wt1 so top_durable_reclaimable has a sizable target
            build_dir = wt1 / "build"
            build_dir.mkdir(parents=True, exist_ok=True)
            (build_dir / "artifact.bin").write_bytes(b"A" * (128 * 1024))

            _backdate_tree(repos, days_ago=15)
            _backdate_tree(wt_root, days_ago=15)

            base_cfg = {
                "schema": "disk-hygiene.config.v1",
                "repo_roots": [str(repos)],
                "worktree_roots": [str(wt_root)],
                "salvage_root": str(state / "salvage"),
                "snapshot_dir": str(state / "snapshots"),
                "thresholds": {"recent_activity_minutes": 60, "idle_build_days": 7},
                "watch": {
                    "min_free_gib": 0,
                    "min_free_percent": 0,
                    "max_daily_growth_gib": 100,
                    "max_stale_worktrees": 10,
                    "quiet_window_hours": 6,
                },
            }
            cfg = _write_config(root / "config.json", base_cfg)

            # First check records baseline snapshot with healthy thresholds
            p0 = _run_cli(["watch", "--check", "--config", str(cfg), "--json"])
            self.assertEqual(p0.returncode, 0, p0.stderr)
            self.assertFalse(json.loads(p0.stdout)["alert"])

            # Introduce rapid growth in repos root (> 0.0001 GiB ~= 107 KiB)
            growth_blob = repo / "build" / "spike.bin"
            growth_blob.parent.mkdir(parents=True, exist_ok=True)
            growth_blob.write_bytes(os.urandom(512 * 1024))
            _backdate_tree(repo / "build", days_ago=15)

            # Lower thresholds so all 3 rules fire:
            # - low_headroom via huge min_free_gib
            # - rapid_growth via 0.0001 GiB
            # - stale_worktrees via max_stale_worktrees=2 (2 merged_clean + 1 missing = 3; locked excluded!)
            base_cfg["watch"].update(
                {
                    "min_free_gib": 100_000_000,
                    "min_free_percent": 0,
                    "max_daily_growth_gib": 0.0001,
                    "max_stale_worktrees": 2,
                    "quiet_window_hours": 6,
                }
            )
            _write_config(cfg, base_cfg)

            before_repos = _tree_digest(repos)
            before_wts = _tree_digest(wt_root)

            p1 = _run_cli(["watch", "--check", "--config", str(cfg), "--json"])
            self.assertEqual(p1.returncode, 0, p1.stderr + p1.stdout)
            self.assertEqual(before_repos, _tree_digest(repos))
            self.assertEqual(before_wts, _tree_digest(wt_root))

            out1 = json.loads(p1.stdout)
            self.assertTrue(out1["ok"])
            self.assertTrue(out1["alert"])
            self.assertTrue(out1["alert_recorded"])
            self.assertFalse(out1["suppressed_by_quiet_window"])
            self.assertIsNotNone(out1["alert_fingerprint"])
            rule_names = {r["rule"] for r in out1["triggered_rules"]}
            self.assertEqual(rule_names, {"low_headroom", "rapid_growth", "stale_worktrees"})

            # Locked worktree must NOT be counted as stale (2 merged_clean + 1 missing == 3)
            self.assertEqual(out1["worktree_clutter"]["merged_clean_idle"], 2)
            self.assertEqual(out1["worktree_clutter"]["missing_prunable"], 1)
            self.assertEqual(out1["worktree_clutter"]["stale_total"], 3)
            self.assertGreaterEqual(out1["worktree_clutter"]["live_protected"], 1)

            # Growth summary & durable reclaimables present
            self.assertTrue(out1["top_growth_deltas"])
            self.assertEqual(out1["top_growth_deltas"][0]["root"], str(repos.resolve()))
            self.assertGreaterEqual(out1["top_growth_deltas"][0]["delta_bytes"], 512 * 1024)
            self.assertTrue(out1["top_durable_reclaimable"])

            alerts_log = Path(out1["alerts_log_path"])
            self.assertTrue(alerts_log.is_file())
            lines = [ln for ln in alerts_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines), 1)

            # Immediate re-run must be suppressed by the 6h quiet window without appending duplicate alerts
            p2 = _run_cli(["watch", "--check", "--config", str(cfg), "--json"])
            self.assertEqual(p2.returncode, 0, p2.stderr)
            out2 = json.loads(p2.stdout)
            self.assertFalse(out2["alert"])
            self.assertFalse(out2["alert_recorded"])
            self.assertTrue(out2["suppressed_by_quiet_window"])
            self.assertEqual(out2["triggered_rules"], [])
            suppressed_names = {r["rule"] for r in out2["suppressed_rules"]}
            self.assertEqual(suppressed_names, {"low_headroom", "stale_worktrees"})
            lines_after = [ln for ln in alerts_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines_after), 1, "quiet-window suppression must not append duplicate alert records")

            # Text mode reports suppression cleanly
            p2_text = _run_cli(["watch", "--check", "--config", str(cfg), "--text"])
            self.assertEqual(p2_text.returncode, 0, p2_text.stderr)
            self.assertIn("SUPPRESSED", p2_text.stdout)

            # --ignore-quiet-window bypasses suppression explicitly
            p3 = _run_cli(["watch", "--check", "--ignore-quiet-window", "--config", str(cfg), "--json"])
            self.assertEqual(p3.returncode, 0, p3.stderr)
            out3 = json.loads(p3.stdout)
            self.assertTrue(out3["alert"])
            self.assertTrue(out3["alert_recorded"])
            self.assertFalse(out3["suppressed_by_quiet_window"])
            self.assertEqual({r["rule"] for r in out3["triggered_rules"]}, {"low_headroom", "stale_worktrees"})
            lines_forced = [ln for ln in alerts_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            self.assertEqual(len(lines_forced), 2)

    def test_ac07_24h_baseline_percent_headroom_and_quiet_window_expiry(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repos = root / "repos"
            state = root / "state"
            snap_dir = state / "snapshots"
            repo = repos / "proj"
            _init_repo(repo)
            (repo / "build").mkdir(parents=True, exist_ok=True)
            (repo / "build" / "big.bin").write_bytes(os.urandom(384 * 1024))
            _backdate_tree(repos, days_ago=10)

            now = dh_snapshots.utc_now()
            # Write a 24h-ago snapshot showing 0 bytes and a 5m-ago snapshot showing current bytes
            snap_24h_dt = now - timedelta(hours=24)
            snap_5m_dt = now - timedelta(minutes=5)
            head = dh_snapshots.collect_headroom(repos)
            rec_24h = dh_snapshots.build_snapshot_record(
                generated_at=snap_24h_dt,
                headroom=head,
                root_totals={str(repos.resolve()): 0},
                category_totals={},
                worktree_summary={},
            )
            rec_5m = dh_snapshots.build_snapshot_record(
                generated_at=snap_5m_dt,
                headroom=head,
                root_totals={str(repos.resolve()): 10 * 1024 * 1024},
                category_totals={},
                worktree_summary={},
            )
            dh_snapshots.save_snapshot(snap_dir, rec_24h, snap_24h_dt)
            dh_snapshots.save_snapshot(snap_dir, rec_5m, snap_5m_dt)

            # Seed an expired quiet-window state from 8 hours ago
            expired_ts = dh_snapshots.format_iso(now - timedelta(hours=8))
            state_path = state / "watch-state.json"
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_text(
                json.dumps(
                    {
                        "schema": "disk-hygiene.watch-state.v1",
                        "last_checked_at": expired_ts,
                        "last_alert_at": expired_ts,
                        "last_alert_rules": ["low_headroom", "rapid_growth"],
                        "active_rule_timestamps": {
                            "low_headroom": expired_ts,
                            "rapid_growth": expired_ts,
                        },
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            cfg = _write_config(
                root / "config.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(repos)],
                    "salvage_root": str(state / "salvage"),
                    "snapshot_dir": str(snap_dir),
                    "watch": {
                        "min_free_gib": 0,
                        "min_free_percent": 100.0,
                        "max_daily_growth_gib": 0.0001,
                        "max_stale_worktrees": 5,
                        "quiet_window_hours": 6,
                        "state_path": str(state_path),
                    },
                },
            )

            proc = _run_cli(["watch", "--check", "--config", str(cfg), "--json"])
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout)
            self.assertTrue(out["alert"], "expired quiet window should allow alert to fire again")
            self.assertEqual(out["growth_baseline_window"], "window_24h")
            rules = {r["rule"]: r for r in out["triggered_rules"]}
            self.assertIn("low_headroom", rules)
            self.assertTrue(rules["low_headroom"]["details"]["breached_percent"])
            self.assertFalse(rules["low_headroom"]["details"]["breached_gib"])
            self.assertIn("rapid_growth", rules)
            self.assertEqual(rules["rapid_growth"]["details"]["baseline_window"], "window_24h")

    def test_ac08_render_schedule_launchd_cron_prompt_never_touches_launch_agents(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fake_home = root / "home"
            fake_home.mkdir(parents=True, exist_ok=True)
            fake_launch_agents = fake_home / "Library" / "LaunchAgents"
            real_launch_agents = Path.home() / "Library" / "LaunchAgents"
            real_before = sorted(p.name for p in real_launch_agents.iterdir()) if real_launch_agents.is_dir() else None

            state = root / "state"
            cfg = _write_config(
                root / "config.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "repo_roots": [str(root / "repos")],
                    "salvage_root": str(state / "salvage"),
                    "snapshot_dir": str(state / "snapshots"),
                    "watch": {
                        "interval_seconds": 14400,
                        "state_path": str(state / "watch-state.json"),
                    },
                },
            )

            env = {"HOME": str(fake_home)}

            # 1. launchd raw XML output parses with plistlib.loads and is strictly non-daemon
            p_launchd = _run_cli(["watch", "--render-schedule", "launchd", "--config", str(cfg)], env=env)
            self.assertEqual(p_launchd.returncode, 0, p_launchd.stderr)
            plist = plistlib.loads(p_launchd.stdout.encode("utf-8"))
            self.assertEqual(plist["Label"], "io.agentskills.disk-hygiene.watch")
            self.assertEqual(plist["StartInterval"], 14400)
            self.assertIs(plist["RunAtLoad"], False)
            self.assertFalse(plist.get("KeepAlive", False), "plist must be non-daemon interval job")
            self.assertNotIn("KeepAlive", plist)
            prog = plist["ProgramArguments"]
            self.assertIn(str(CLI_SCRIPT.resolve()), prog)
            self.assertIn("--config", prog)
            self.assertIn(str(cfg.resolve()), prog)
            self.assertIn("watch", prog)
            self.assertIn("--check", prog)
            self.assertIn("--json", prog)
            self.assertTrue(plist["StandardOutPath"].startswith(str(state.resolve())))
            self.assertTrue(plist["StandardErrorPath"].startswith(str(state.resolve())))

            # launchd with --json wrapper and --interval-seconds override
            p_launchd_json = _run_cli(
                ["watch", "--render-schedule", "launchd", "--interval-seconds", "7200", "--config", str(cfg), "--json"],
                env=env,
            )
            self.assertEqual(p_launchd_json.returncode, 0, p_launchd_json.stderr)
            j_launchd = json.loads(p_launchd_json.stdout)
            self.assertTrue(j_launchd["ok"])
            self.assertFalse(j_launchd["written"])
            self.assertEqual(j_launchd["format"], "launchd")
            self.assertEqual(j_launchd["interval_seconds"], 7200)
            self.assertEqual(plistlib.loads(j_launchd["rendered"].encode("utf-8"))["StartInterval"], 7200)

            # 2. cron template
            p_cron = _run_cli(["watch", "--render-schedule", "cron", "--config", str(cfg)], env=env)
            self.assertEqual(p_cron.returncode, 0, p_cron.stderr)
            cron_lines = [ln for ln in p_cron.stdout.splitlines() if ln.strip()]
            self.assertTrue(all(ln.startswith("#") for ln in cron_lines), "cron template must be commented opt-in")
            self.assertIn("0 */4 * * *", p_cron.stdout)
            self.assertIn(str(CLI_SCRIPT.resolve()), p_cron.stdout)
            self.assertIn("watch --check --json", p_cron.stdout)

            # 3. prompt template
            p_prompt = _run_cli(["watch", "--render-schedule", "prompt", "--config", str(cfg)], env=env)
            self.assertEqual(p_prompt.returncode, 0, p_prompt.stderr)
            self.assertIn("/schedule", p_prompt.stdout)
            self.assertIn("watch --check --json", p_prompt.stdout)
            self.assertIn("plan_hash", p_prompt.stdout)

            # 4. Rendering works even when config does not yet exist, without writing anything
            missing_cfg = root / "not-yet-created" / "config.json"
            p_missing = _run_cli(["watch", "--render-schedule", "launchd", "--config", str(missing_cfg)], env=env)
            self.assertEqual(p_missing.returncode, 0, p_missing.stderr)
            plist_missing = plistlib.loads(p_missing.stdout.encode("utf-8"))
            self.assertEqual(plist_missing["StartInterval"], 14400)
            self.assertFalse(missing_cfg.parent.exists())

            # 5. Malformed existing config still fails closed
            bad_cfg = root / "bad.json"
            bad_cfg.write_text("{not valid json", encoding="utf-8")
            p_bad = _run_cli(["watch", "--render-schedule", "launchd", "--config", str(bad_cfg)], env=env)
            self.assertEqual(p_bad.returncode, 2)
            self.assertEqual(json.loads(p_bad.stdout)["error"]["code"], "invalid_config")

            # Verify ZERO writes to fake or real LaunchAgents
            self.assertFalse(fake_launch_agents.exists())
            real_after = sorted(p.name for p in real_launch_agents.iterdir()) if real_launch_agents.is_dir() else None
            self.assertEqual(real_before, real_after)


if __name__ == "__main__":
    unittest.main()
