"""Offline disposable-fixture tests for local removal: links in read-only trees and orphans nested in a checkout."""
from __future__ import annotations

import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
CLI_SCRIPT = SCRIPTS_DIR / "disk_hygiene.py"

for entry in (SCRIPTS_DIR, Path(__file__).resolve().parent):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from fixture_isolation import isolate_config, isolated_env, make_stale_worktree  # noqa: E402
import dh_apply  # noqa: E402
import dh_archive  # noqa: E402
import dh_config  # noqa: E402

IS_ROOT = hasattr(os, "geteuid") and os.geteuid() == 0


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", str(CLI_SCRIPT), *args], env=isolated_env(), capture_output=True, text=True, check=False
    )


def _git(repo: Path, *args: str) -> None:
    identity = ["-c", "user.name=Fixture Tester", "-c", "user.email=fixture@example.invalid"]
    subprocess.run(["git", "-C", str(repo), *identity, *args], capture_output=True, text=True, check=True)


def _init_repo(repo: Path) -> Path:
    repo.mkdir(parents=True)
    _git(repo, "init", "-b", "main")
    (repo / "README.md").write_text("hello\n", encoding="utf-8")
    _git(repo, "add", "README.md")
    _git(repo, "commit", "-m", "initial commit")
    return repo


def _backdate(root: Path) -> None:
    old = time.time() - 10 * 86400.0
    for dirpath, _dirs, files in os.walk(root, topdown=False):
        for name in files:
            os.utime(Path(dirpath) / name, (old, old), follow_symlinks=False)
        os.utime(dirpath, (old, old))


def _write_config(root: Path, **data: object) -> Path:
    path = root / "cfg.json"
    data = {"schema": "disk-hygiene.config.v1", **data}
    path.write_text(json.dumps(isolate_config(data, path)), encoding="utf-8")
    return path


@unittest.skipIf(IS_ROOT, "root ignores directory permissions")
class TestReadOnlyTreeRemoval(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.outside = self.root / "outside"
        self.outside.mkdir()
        (self.outside / "keep.txt").write_text("keep\n", encoding="utf-8")
        self.outside.chmod(0o555)
        (self.outside / "keep.txt").chmod(0o444)
        self.addCleanup(self.outside.chmod, 0o755)

    def _frozen_tree(self, name: str) -> Path:
        """A read-only tree whose links leave it: to a directory, a file and nothing.

        Each link is alone in its directory. Any sibling file that failed first would make the
        directory writable, and the link would then unlink without reaching the retry handler.
        """
        target = self.root / "staging" / name
        build = target / "src" / "build"
        links = {
            build / "to-dir" / ".cpm-cache": self.outside,
            build / "to-file" / "link": self.outside / "keep.txt",
            build / "dangling" / "link": self.root / "gone" / "cache",
        }
        for link, destination in links.items():
            link.parent.mkdir(parents=True)
            link.symlink_to(destination)
        (target / "src" / "notes.md").write_text("notes\n", encoding="utf-8")
        _backdate(target)
        frozen = [*(link.parent for link in links), build, build.parent]
        for path in frozen:
            path.chmod(0o555)
        self.addCleanup(self._thaw, frozen)
        return target

    @staticmethod
    def _thaw(frozen: list[Path]) -> None:
        for path in reversed(frozen):
            if path.exists():
                path.chmod(0o755)

    def _assert_outside_untouched(self) -> None:
        self.assertEqual((self.outside / "keep.txt").read_text(encoding="utf-8"), "keep\n")
        self.assertEqual(stat.S_IMODE(self.outside.stat().st_mode), 0o555)
        self.assertEqual(stat.S_IMODE((self.outside / "keep.txt").stat().st_mode), 0o444)

    def test_remove_dir_deletes_outward_links_without_touching_their_targets(self) -> None:
        target = self._frozen_tree("remove")
        dh_apply._remove_path_permanently(target)
        self.assertFalse(os.path.lexists(target))
        self._assert_outside_untouched()

    def _archive_config(self) -> dh_config.DiskHygieneConfig:
        cold = self.root / "cold"
        cold.mkdir()
        path = _write_config(
            self.root,
            staging_globs=[str(self.root / "staging" / "*")],
            cold_archive={
                "backend": "mounted-path",
                "target": str(cold),
                "require_mountpoint": False,
                "min_free_bytes": 1024,
            },
        )
        return dh_config.load_config(path)

    def test_archive_removes_the_local_copy_and_records_it(self) -> None:
        target = self._frozen_tree("archive")
        config = self._archive_config()
        record = dh_archive.execute_archive_and_remove(
            target=target, category="staging-dir", strip_builds=True, estimated_reclaim_bytes=1, config=config
        )
        self.assertFalse(os.path.lexists(target))
        self._assert_outside_untouched()
        payload = Path(record["archive_uri"]) / "payload"
        self.assertEqual((payload / "src" / "notes.md").read_text(encoding="utf-8"), "notes\n")
        self.assertIn(str(target), config.archive_index_path.read_text(encoding="utf-8"))

    def test_failed_local_removal_says_where_the_verified_archive_is(self) -> None:
        target = self._frozen_tree("stuck")
        config = self._archive_config()
        with mock.patch.object(dh_archive.shutil, "rmtree", side_effect=PermissionError("denied")):
            with self.assertRaises(dh_archive.ArchiveError) as caught:
                dh_archive.execute_archive_and_remove(
                    target=target, category="staging-dir", strip_builds=True, estimated_reclaim_bytes=1, config=config
                )
        self.assertEqual(caught.exception.code, "local_removal_failed")
        self.assertIn(str(self.root / "cold"), caught.exception.message)
        self.assertIn("denied", caught.exception.message)


class TestNestedOrphanApply(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.repo = _init_repo(self.root / "repos" / "alpha")

    def _plan(self, *, worktree_roots: list[Path]) -> tuple[Path, Path, dict]:
        _backdate(self.root)
        cfg = _write_config(
            self.root,
            repo_roots=[str(self.root / "repos")],
            worktree_roots=[str(path) for path in worktree_roots],
        )
        plan_path = self.root / "plan.json"
        proc = _run_cli("plan", "--config", str(cfg), "--worktrees-only", "--out", str(plan_path), "--json")
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
        return cfg, plan_path, json.loads(proc.stdout)

    def _apply(self, cfg: Path, plan_path: Path, plan: dict) -> dict:
        proc = _run_cli(
            "apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan["plan_hash"], "--json"
        )
        return json.loads(proc.stdout)

    def test_orphan_in_a_checkouts_worktree_container_is_removed(self) -> None:
        orphan = make_stale_worktree(self.repo / ".claude" / "worktrees" / "release", self.repo)
        (orphan / "notes.txt").write_text("orphan\n", encoding="utf-8")
        cfg, plan_path, plan = self._plan(worktree_roots=[])
        self.assertEqual([a["path"] for a in plan["actions"]], [str(orphan)])
        result = self._apply(cfg, plan_path, plan)
        self.assertEqual(result["summary"]["applied"], 1, msg=result)
        self.assertFalse(orphan.exists())
        self.assertTrue((self.repo / "README.md").is_file())

    def test_orphan_in_a_configured_root_inside_a_checkout_is_removed(self) -> None:
        orphan = make_stale_worktree(self.repo / "trees" / "release", self.repo)
        cfg, plan_path, plan = self._plan(worktree_roots=[self.repo / "trees"])
        result = self._apply(cfg, plan_path, plan)
        self.assertEqual(result["summary"]["applied"], 1, msg=result)
        self.assertFalse(orphan.exists())

    def test_directory_registered_again_after_planning_is_blocked(self) -> None:
        orphan = make_stale_worktree(self.repo / ".claude" / "worktrees" / "release", self.repo)
        cfg, plan_path, plan = self._plan(worktree_roots=[])
        self.assertEqual(len(plan["actions"]), 1)
        # Same directory (identity kept), now a live registered worktree.
        _git(self.repo, "worktree", "add", "-b", "release", str(self.root / "elsewhere"), "main")
        (orphan / ".git").write_bytes((self.root / "elsewhere" / ".git").read_bytes())
        (self.repo / ".git" / "worktrees" / "elsewhere" / "gitdir").write_text(f"{orphan}/.git\n", encoding="utf-8")
        _backdate(orphan)
        result = self._apply(cfg, plan_path, plan)
        self.assertEqual(result["summary"]["applied"], 0)
        self.assertIn("registered_worktree_detected", result["results"][0]["blocking_preconditions"])
        self.assertTrue(orphan.is_dir())

    def test_only_a_worktree_container_separates_a_target_from_its_checkout(self) -> None:
        config = dh_config.load_config(_write_config(self.root, worktree_roots=[str(self.root)]))
        container = self.repo / ".claude" / "worktrees"
        linked = container / "live"
        checkouts = {self.repo, linked}
        overlaps = dh_apply.overlaps_registered_checkout
        self.assertFalse(overlaps(container / "release", checkouts, config))
        self.assertFalse(overlaps(self.root / "unrelated", checkouts, config))
        for path in (
            self.repo,
            self.repo / "src",
            container,
            container.parent,
            linked,
            linked / "src",
            self.root / "repos",
        ):
            with self.subTest(path=path):
                self.assertTrue(overlaps(path, checkouts, config))


if __name__ == "__main__":
    unittest.main()
