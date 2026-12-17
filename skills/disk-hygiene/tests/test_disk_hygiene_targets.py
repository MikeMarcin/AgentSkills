"""Fixture tests for shared sizing, worktree liveness boundaries, orphan evidence and scoped refresh."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_disk_hygiene_prune import (  # noqa: E402  (also puts scripts/ on sys.path)
    _backdate_tree,
    _git,
    _init_repo,
    _run_cli,
    _write_config,
)
from fixture_isolation import make_stale_worktree  # noqa: E402

import dh_apfs  # noqa: E402
import dh_liveness  # noqa: E402
import dh_orphans  # noqa: E402


class _Holder:
    """A real process whose CWD is the given directory."""

    def __init__(self, cwd: Path) -> None:
        self._cwd = cwd

    def __enter__(self) -> subprocess.Popen:
        self._proc = subprocess.Popen(
            [sys.executable, "-c", "print('up', flush=True); import time; time.sleep(120)"],
            cwd=str(self._cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        assert self._proc.stdout is not None
        self._proc.stdout.readline()
        return self._proc

    def __exit__(self, *_exc: object) -> None:
        self._proc.kill()
        self._proc.wait(timeout=5)
        assert self._proc.stdout is not None
        self._proc.stdout.close()


class _Fixture(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve()
        self.repos = self.root / "repos"
        self.wts = self.root / "wts"
        self.wts.mkdir()
        self.repo = self.repos / "app"
        _init_repo(self.repo)

    def config(self, **extra: object) -> Path:
        _backdate_tree(self.root, days_ago=10)
        data = {
            "schema": "disk-hygiene.config.v1",
            "repo_roots": [str(self.repos)],
            "worktree_roots": [str(self.wts)],
        }
        self.cfg = _write_config(self.root / "cfg.json", {**data, **extra})
        return self.cfg

    def worktree(self, path: Path, *, branch: str | None = None) -> Path:
        _git(self.repo, "worktree", "add", "-b", branch or path.name, str(path), "main")
        return path

    def cli(self, *args: object, code: int = 0) -> dict:
        command, *rest = [str(arg) for arg in args]
        res = _run_cli([command, "--config", str(self.cfg), *rest])
        self.assertEqual(res.returncode, code, msg=res.stdout + res.stderr)
        return json.loads(res.stdout)

    def scan(self, *args: object) -> dict:
        self.scan_path = self.root / "scan.json"
        return self.cli("scan", "--no-snapshot", "--out", self.scan_path, *args)

    def item(self, payload: dict, path: Path, category: str = "worktree") -> dict:
        found = [it for it in payload["items"] if it["path"] == str(path) and it["category"] == category]
        self.assertEqual(len(found), 1, msg=f"{category} {path}: {found}")
        return found[0]

    def apply(self, plan: dict, code: int = 0) -> dict:
        return self.cli("apply", "--plan", plan["plan_path"], "--approve-plan", plan["plan_hash"], code=code)

    def plan(self, *args: object, code: int = 0) -> dict:
        return self.cli("plan", "--out", self.root / "plan.json", *args, code=code)


class TestSizeIndex(unittest.TestCase):
    def test_overlapping_targets_match_separate_walks(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            inner = root / "wt" / "build"
            inner.mkdir(parents=True)
            (root / "wt" / "a.bin").write_bytes(b"a" * 70_000)
            (inner / "b.bin").write_bytes(b"b" * 130_000)
            # One inode linked inside and outside the build dir counts once per target.
            os.link(inner / "b.bin", root / "wt" / "b-link.bin")
            os.symlink(inner / "b.bin", root / "wt" / "sym")
            (root / "wt" / "üñí.txt").write_text("name", encoding="utf-8")
            for idx in range(700):  # more entries than one bulk buffer holds
                (inner / f"generated-object-file-with-a-long-name-{idx:04d}.o").write_bytes(b"x")
            if sys.platform == "darwin":
                subprocess.run(["cp", "-c", str(root / "wt" / "a.bin"), str(inner / "clone.bin")], check=True)

            def facts(report: dh_apfs.SizeReport) -> tuple:
                return report.to_dict(include_clone_groups=False), round(report.latest_mtime, 3)

            targets = [root, root / "wt", inner, root / "wt" / "a.bin"]
            shared = dh_apfs.SizeIndex()
            shared.walk([root])
            reverse = dh_apfs.SizeIndex(workers=1)
            exact = dh_apfs.SizeIndex(exact_private=True)
            for target in targets:
                expected = facts(dh_apfs.measure_path(target))
                self.assertEqual(facts(shared.measure(target)), expected, msg=str(target))
                self.assertEqual(facts(exact.measure(target)), expected, msg=str(target))
            for target in reversed(targets):
                self.assertEqual(facts(reverse.measure(target)), facts(shared.measure(target)), msg=str(target))

            blocks: dict[int, int] = {}
            for dirpath, _dirs, files in os.walk(root):
                for name in files:
                    st = os.lstat(os.path.join(dirpath, name))
                    if not os.path.islink(os.path.join(dirpath, name)):
                        blocks[st.st_ino] = st.st_blocks * 512
            self.assertEqual(shared.measure(root).logical_bytes, sum(blocks.values()))
            portable = dh_apfs.measure_path(root, allow_apfs=False)
            self.assertEqual(portable.logical_bytes, sum(blocks.values()))
            self.assertEqual(portable.file_count, shared.measure(root).file_count)
            self.assertEqual(shared.measure(root / "absent").logical_bytes, 0)


class TestLivenessBoundaries(_Fixture):
    def test_parent_checkout_cwd_releases_only_nested_registered_worktrees(self) -> None:
        nested = self.worktree(self.repo / ".claude" / "worktrees" / "idle")
        (nested / "build").mkdir()
        (nested / "build" / "o.bin").write_bytes(b"o" * 4096)
        stale = make_stale_worktree(self.repo / ".claude" / "worktrees" / "stale", self.repo)
        (self.repo / "build").mkdir()
        (self.repo / "build" / "o.bin").write_bytes(b"o" * 4096)
        self.config()

        with _Holder(self.repo) as holder:
            data = self.scan()
            main = self.item(data, self.repo)
            self.assertEqual(main["classification"], "live-protected")
            source = next(src for src in main["protected_by"] if src.get("pid") == holder.pid)
            self.assertEqual(source["cwd"], str(self.repo))
            self.assertTrue(source["command"])
            # The parent's own build dir and an unregistered directory get no boundary of their own.
            self.assertEqual(self.item(data, self.repo / "build", "build-dir")["classification"], "live-protected")
            self.assertEqual(self.item(data, stale, "orphan-worktree-dir")["classification"], "live-protected")
            self.assertEqual(self.item(data, nested)["classification"], "durable-reclaimable")
            self.assertEqual(self.item(data, nested / "build", "build-dir")["classification"], "durable-reclaimable")

            # Apply re-checks with the same boundary while the parent session is still open.
            plan = self.plan("--from-scan", self.scan_path, "--items", self.item(data, nested / "build", "build-dir")["id"])
            self.assertEqual(self.apply(plan)["summary"]["applied"], 1)
            self.assertFalse((nested / "build").exists())
            _backdate_tree(nested)
            plan = self.plan("--from-scan", self.scan_path, "--items", self.item(data, nested)["id"])
            self.assertEqual(self.apply(plan)["summary"]["applied"], 1)
            self.assertFalse(nested.exists())

        report = _run_cli(["report", "--config", str(self.cfg), "--from-scan", str(self.scan_path)]).stdout
        self.assertIn(f"pid {holder.pid}", report)
        blockers = report[report.index("Sessions protecting") : report.index("\n2. ")]
        self.assertIn(f"{self.repo}: ", blockers)
        self.assertIn(f" {holder.pid}; 2 item(s)", blockers)

    def test_cwd_inside_worktree_protects_it_and_its_build_dir(self) -> None:
        nested = self.worktree(self.repo / ".claude" / "worktrees" / "busy")
        # Outside every configured root: only its registration makes it plannable, so its CWD must count.
        outside = self.worktree(self.root / "elsewhere" / "busy-outside")
        for checkout in (nested, outside):
            (checkout / "build").mkdir()
            (checkout / "build" / "o.bin").write_bytes(b"o" * 4096)
        self.config()
        with _Holder(nested), _Holder(outside):
            data = self.scan()
        for checkout in (nested, outside):
            self.assertIn("active-process-cwd", self.item(data, checkout)["reason_codes"])
            self.assertIn("active-process-cwd", self.item(data, checkout / "build", "build-dir")["reason_codes"])

    def test_boundary_needs_same_repository_and_a_real_linked_worktree(self) -> None:
        nested = self.worktree(self.repo / "nested")
        bucket = self.wts / "bucket"
        in_bucket = self.worktree(bucket / "wt")
        live = dh_liveness.LivenessSnapshot()

        def protected(target: Path, cwd: Path) -> bool:
            return dh_liveness._cwd_protects_target(target, cwd, [self.repos, self.wts], live)

        self.assertTrue(protected(nested, self.repo), "unregistered nested directory")
        live.register_checkout(self.repo, Path("repo-a"), linked=False)
        live.register_checkout(nested, Path("repo-b"), linked=True)
        self.assertTrue(protected(nested, self.repo), "another repository's checkout")
        live.register_checkout(nested, Path("repo-a"), linked=True)
        live.register_checkout(in_bucket, Path("repo-a"), linked=True)
        self.assertFalse(protected(nested, self.repo))
        self.assertTrue(protected(nested / "build", nested))
        self.assertTrue(protected(self.repo, nested), "a CWD below the target always protects it")
        self.assertTrue(protected(in_bucket, bucket), "a plain container is not a parent checkout")
        (nested / ".git").unlink()
        self.assertTrue(protected(nested, self.repo), "registration without a worktree on disk")


class TestOrphanEvidence(_Fixture):
    def test_only_proven_stale_worktrees_and_stubs_are_orphans(self) -> None:
        gone = make_stale_worktree(self.wts / "gone", self.repo)
        (gone / "work.txt").write_text("x", encoding="utf-8")
        nested_gone = make_stale_worktree(self.wts / "ab12" / "app", self.repo)
        (self.wts / "stub" / "app").mkdir(parents=True)
        registered = self.worktree(self.wts / "bucket" / "live")
        (self.wts / "bucket" / "emptied").mkdir()
        invalid_admin = self.repo / ".git" / "worktrees" / "husk"
        invalid_admin.mkdir(parents=True)
        husk = make_stale_worktree(self.wts / "husk", self.repo)

        _init_repo(self.wts / "standalone")
        (self.wts / "website" / "assets").mkdir(parents=True)
        (self.wts / "website" / "index.html").write_text("<p>", encoding="utf-8")
        (self.wts / "project" / "empty-sub").mkdir(parents=True)
        (self.wts / "project" / "notes.md").write_text("keep", encoding="utf-8")
        other = self.root / "unwatched" / "other"
        _init_repo(other)
        _git(other, "worktree", "add", "-b", "theirs", str(self.wts / "theirs"), "main")
        _git(other, "worktree", "add", "-b", "moved", str(self.root / "before-move"), "main")
        (self.root / "before-move").rename(self.wts / "moved")
        submodule = self.wts / "submodule"
        submodule.mkdir()
        (submodule / ".git").write_text("gitdir: ../../gone/.git/modules/lib\n", encoding="utf-8")
        unmounted = self.wts / "unmounted"
        unmounted.mkdir()
        (unmounted / ".git").write_text("gitdir: /Volumes/absent-disk/r/.git/worktrees/x\n", encoding="utf-8")
        self.config()

        data = self.scan()
        orphans = {row["path"]: row["evidence"] for row in data["orphans"]}
        self.assertEqual(
            orphans,
            {
                str(gone): dh_orphans.EVIDENCE_MISSING_ADMIN,
                str(nested_gone): dh_orphans.EVIDENCE_MISSING_ADMIN,
                str(husk): dh_orphans.EVIDENCE_INVALID_ADMIN,
                str(self.wts / "stub"): dh_orphans.EVIDENCE_EMPTY_STUB,
                str(self.wts / "bucket" / "emptied"): dh_orphans.EVIDENCE_EMPTY_STUB,
            },
        )
        left_alone = {Path(row["path"]).name: row["reason"] for row in data["unverified_worktree_dirs"]}
        self.assertEqual(
            left_alone,
            {
                "standalone": dh_orphans.NOTE_STANDALONE,
                "website": dh_orphans.NOTE_NO_EVIDENCE,
                "project": dh_orphans.NOTE_NO_EVIDENCE,
                "theirs": dh_orphans.NOTE_REGISTERED,
                "moved": dh_orphans.NOTE_MOVED,
                "submodule": dh_orphans.NOTE_NOT_WORKTREE,
                "unmounted": dh_orphans.NOTE_UNPROVABLE,
            },
        )
        plan = self.plan("--tier", "safe-durable")
        self.assertEqual({act["path"] for act in plan["actions"]}, {*orphans, str(registered)})

    def test_apply_blocks_an_orphan_that_lost_its_evidence(self) -> None:
        orphan = make_stale_worktree(self.wts / "reused", self.repo)
        stub = self.wts / "stub"
        stub.mkdir()
        self.config()
        plan = self.plan("--worktrees-only")
        self.assertEqual(len(plan["actions"]), 2)
        (orphan / ".git").unlink()
        (orphan / "new-project.txt").write_text("mine now", encoding="utf-8")
        (stub / "new.txt").write_text("mine now", encoding="utf-8")
        _backdate_tree(self.wts)
        rows = self.apply(plan, code=1)["results"]
        self.assertEqual([row["blocking_preconditions"] for row in rows], [["orphan_evidence_missing"]] * 2)
        self.assertTrue((orphan / "new-project.txt").is_file())
        self.assertTrue((stub / "new.txt").is_file())


class TestContainmentAndParents(_Fixture):
    def test_registered_worktree_outside_roots_scans_plans_and_applies(self) -> None:
        outside = self.worktree(self.root / "elsewhere" / "wt-out")
        swapped = self.worktree(self.root / "elsewhere" / "wt-swapped")
        self.config()
        data = self.scan()
        ids = [self.item(data, path)["id"] for path in (outside, swapped)]
        self.assertFalse([it for it in data["items"] if it.get("plan_blocked_by")])
        plan = self.plan("--from-scan", self.scan_path, "--items", ",".join(ids))
        self.assertEqual(len(plan["actions"]), 2)

        victim = self.root / "victim"
        swapped.rename(victim)
        os.symlink(victim, swapped)
        rows = {row["path"]: row for row in self.apply(plan, code=1)["results"]}
        self.assertEqual(rows[str(outside)]["status"], "applied")
        self.assertFalse(outside.exists())
        self.assertTrue((self.root / "elsewhere").is_dir(), "no worktree root, so no parent cleanup")
        self.assertIn("symlink_escape", rows[str(swapped)]["blocking_preconditions"])
        self.assertTrue((victim / "README.md").is_file())

        # An unregistered directory there is still out of bounds, even in a hash-approved plan.
        stray = self.root / "elsewhere" / "stray"
        stray.mkdir()
        _backdate_tree(stray)
        plan_file = Path(plan["plan_path"])
        forged = json.loads(plan_file.read_text(encoding="utf-8"))
        forged["actions"] = [{**forged["actions"][0], "action": "remove-dir", "path": str(stray)}]
        import dh_plan

        forged["actions"][0]["target_identity"] = dh_plan.capture_target_identity(stray)
        forged["plan_hash"] = dh_plan.compute_plan_hash(forged)
        plan_file.write_text(json.dumps(forged), encoding="utf-8")
        row = self.apply({**forged, "plan_path": str(plan_file)}, code=1)["results"][0]
        self.assertIn("outside_watched_root", row["blocking_preconditions"])
        self.assertTrue(stray.is_dir())

    def test_unwatched_main_repository_is_flagged_by_scan_as_plan_would(self) -> None:
        main = self.root / "unwatched" / "lib"
        _init_repo(main)
        seed = self.repos / "lib-linked"  # a linked checkout is what makes the repository visible
        far = self.root / "elsewhere" / "lib-far"
        _git(main, "worktree", "add", "-b", "seed", str(seed), "main")
        _git(main, "worktree", "add", "-b", "far", str(far), "main")
        self.config()
        data = self.scan()
        item = self.item(data, far)
        self.assertEqual(item["plan_blocked_by"], ["outside_watched_root"])
        self.assertIn(str(main), item["plan_fix"])
        refused = self.plan("--from-scan", self.scan_path, "--items", item["id"], code=2)["refusals"][0]
        self.assertEqual((refused["code"], refused["plan_fix"]), ("outside_watched_root", item["plan_fix"]))

        self.config(repo_roots=[str(self.repos), str(main)])
        data = self.scan()
        self.assertNotIn("plan_blocked_by", self.item(data, far))
        self.assertEqual(len(self.plan("--from-scan", self.scan_path, "--items", item["id"])["actions"]), 1)

    def test_removal_never_takes_a_registered_worktree_inside_the_target(self) -> None:
        outer = self.worktree(self.wts / "outer")
        with (self.repo / ".git" / "info" / "exclude").open("a", encoding="utf-8") as fh:
            fh.write("inner/\n")  # ignored, so `git status` in outer stays clean
        inner = self.worktree(outer / "inner")
        (inner / "README.md").write_text("precious\n", encoding="utf-8")
        clean = self.worktree(self.wts / "clean")
        late = self.worktree(self.wts / "late")
        in_build = self.worktree(self.repo / "build" / "round3")
        self.config()
        data = self.scan()
        outer_item = self.item(data, outer)
        self.assertEqual(outer_item["plan_blocked_by"], ["contains_registered_worktree"])
        self.assertIn(str(inner), outer_item["plan_fix"])
        build_item = self.item(data, self.repo / "build", "build-dir")
        self.assertEqual(build_item["plan_blocked_by"], ["contains_registered_worktree"])

        for selector in ("--items", "--salvage-worktrees", "--allow-dirty"):
            refused = self.plan("--from-scan", self.scan_path, selector, outer_item["id"], code=2)["refusals"]
            self.assertEqual(refused[0]["code"], "contains_registered_worktree", msg=selector)
        plan = self.plan("--from-scan", self.scan_path, "--tier", "safe-durable")
        self.assertEqual({act["path"] for act in plan["actions"]}, {str(clean), str(late), str(in_build)})
        self.assertEqual({row["path"] for row in plan["skipped"]}, {str(outer), str(self.repo / "build")})

        # A worktree added between plan and apply is found by the fresh registration query.
        added = self.worktree(late / "inner", branch="added")
        _backdate_tree(late)
        rows = {row["path"]: row for row in self.apply(plan, code=1)["results"]}
        self.assertIn("contains_registered_worktree", rows[str(late)]["blocking_preconditions"])
        self.assertEqual(rows[str(clean)]["status"], "applied")
        self.assertTrue((added / "README.md").is_file())
        self.assertEqual((inner / "README.md").read_text(encoding="utf-8"), "precious\n")

    def test_emptied_parents_go_with_the_worktree_but_nothing_else_does(self) -> None:
        alone = self.worktree(self.wts / "3aed" / "app", branch="alone")
        shared = self.worktree(self.wts / "8c6b" / "app", branch="shared")
        (shared.parent / "keep.txt").write_text("not empty", encoding="utf-8")
        occupied = self.worktree(self.wts / "f633" / "app", branch="occupied")
        missing = self.worktree(self.wts / "0001" / "app", branch="missing")
        shutil.rmtree(missing)
        nested = self.worktree(self.repo / ".claude" / "worktrees" / "grp" / "app", branch="nested")
        entered = self.worktree(self.repo / ".claude" / "worktrees" / "shell" / "app", branch="entered")
        self.config()
        plan = self.plan("--worktrees-only")
        parents = {act["path"]: act["remove_if_empty"] for act in plan["actions"]}
        self.assertEqual(parents[str(alone)], [str(alone.parent)])
        self.assertEqual(parents[str(nested)], [str(nested.parent)])

        # A CWD in a plain container protects the worktree in it. Below the parent checkout the
        # worktree is its own boundary, but the directory that session sits in must survive.
        with _Holder(occupied.parent), _Holder(entered.parent):
            result = self.apply(plan, code=1)
        rows = {row["path"]: row for row in result["results"]}
        self.assertEqual(rows[str(alone)]["removed_empty_parents"], [str(alone.parent)])
        self.assertEqual(rows[str(occupied)]["status"], "blocked")
        self.assertNotIn("removed_empty_parents", rows[str(shared)])
        self.assertFalse(alone.parent.exists())
        self.assertFalse(missing.parent.exists())
        self.assertFalse(nested.parent.exists())
        self.assertTrue((shared.parent / "keep.txt").is_file())
        self.assertTrue(occupied.is_dir())
        self.assertEqual(rows[str(entered)]["status"], "applied")
        self.assertTrue(entered.parent.is_dir())
        self.assertTrue(self.wts.is_dir())
        self.assertTrue((self.repo / ".claude" / "worktrees").is_dir())
        self.assertEqual([row["path"] for row in self.scan()["orphans"]], [str(entered.parent)])


class TestScopedRefresh(_Fixture):
    def test_plan_rechecks_saved_classification_both_ways(self) -> None:
        unlocked = self.worktree(self.wts / "was-locked")
        dirtied = self.worktree(self.wts / "was-clean")
        vanished = self.worktree(self.wts / "vanished")
        still = self.worktree(self.wts / "still-locked")
        for path in (unlocked, still):
            _git(self.repo, "worktree", "lock", str(path))
        self.config()
        data = self.scan()
        self.assertEqual(self.item(data, unlocked)["classification"], "live-protected")
        self.assertEqual(self.item(data, dirtied)["classification"], "durable-reclaimable")

        _git(self.repo, "worktree", "unlock", str(unlocked))
        (dirtied / "README.md").write_text("precious\n", encoding="utf-8")
        _backdate_tree(dirtied)
        _git(self.repo, "worktree", "remove", str(vanished))

        plan = self.plan("--from-scan", self.scan_path, "--tier", "safe-durable")
        self.assertEqual([act["path"] for act in plan["actions"]], [str(unlocked)])
        self.assertGreater(plan["estimated_reclaim_bytes"], 0)
        changed = {row["path"]: (row["from"], row["to"]) for row in plan["reclassified"]}
        self.assertEqual(
            changed,
            {
                str(unlocked): ("live-protected", "durable-reclaimable"),
                str(dirtied): ("durable-reclaimable", "needs-triage"),
                str(vanished): ("durable-reclaimable", None),
            },
        )
        ids_file = self.root / "ids.txt"
        ids_file.write_text(
            "\n".join(["# reviewed", *(self.item(data, path)["id"] for path in (dirtied, vanished, still))]),
            encoding="utf-8",
        )
        refused = self.plan("--from-scan", self.scan_path, "--items", f"@{ids_file}", code=2)["refusals"]
        self.assertEqual(
            {row["code"] for row in refused},
            {"dirty_or_unmerged_worktree_refused", "stale_scan_item", "live_protected_refused"},
        )
        live = next(row for row in refused if row["code"] == "live_protected_refused")
        self.assertEqual(live["protected_by"][0], {"reason": "git-worktree-locked", "worktree": str(still)})

    def test_scoped_scan_merges_into_the_earlier_scan(self) -> None:
        target = self.worktree(self.wts / "target")
        other = self.worktree(self.wts / "other")
        self.config()
        before = self.scan()
        (target / "new.bin").write_bytes(b"n" * 500_000)
        (other / "new.bin").write_bytes(b"n" * 500_000)
        _backdate_tree(self.wts)

        target_id = self.item(before, target)["id"]
        after = self.cli("scan", "--from-scan", self.scan_path, "--items", target_id, "--out", self.scan_path)
        self.assertEqual(self.item(after, target)["classification"], "needs-triage")
        self.assertGreater(self.item(after, target)["logical_bytes"], 500_000 - 1)
        self.assertEqual(self.item(after, other), self.item(before, other))
        self.assertEqual(len(after["items"]), len(before["items"]))
        self.assertEqual(len(after["worktrees"]), len(before["worktrees"]))
        self.assertEqual(after["root_totals"], before["root_totals"])
        self.assertIsNone(after["snapshot_saved"])
        self.assertEqual(after["scoped_refresh"]["base_generated_at"], before["generated_at"])
        self.assertEqual(after["worktree_summary"]["dirty_or_unmerged"], 1)

        again = self.cli("scan", "--from-scan", self.scan_path, "--paths", other, self.root / "nowhere")
        self.assertEqual(self.item(again, other)["classification"], "needs-triage")
        self.assertEqual(again["scoped_refresh"]["unmatched"], [str(self.root / "nowhere")])
        self.assertEqual(again["scoped_refresh"]["base_generated_at"], before["generated_at"])

        alone = self.cli("scan", "--paths", target)
        self.assertEqual([it["path"] for it in alone["items"]], [str(target)])
        self.assertFalse((self.root / "isolated-state" / "snapshots").exists())
        self.assertEqual(self.cli("scan", "--items", target_id, code=2)["error"]["code"], "invalid_argument")
        unknown = self.cli("scan", "--from-scan", self.scan_path, "--items", "worktree:none", code=2)
        self.assertEqual(unknown["error"]["code"], "unknown_item_id")

    def test_unreadable_git_status_is_never_clean(self) -> None:
        broken = self.worktree(self.wts / "broken")
        self.config()
        data = self.scan()
        plan = self.plan("--from-scan", self.scan_path, "--items", self.item(data, broken)["id"])
        (self.repo / ".git" / "worktrees" / "broken" / "index").write_bytes(b"garbage")
        row = self.apply(plan, code=1)["results"][0]
        self.assertIn("worktree_status_unknown", row["blocking_preconditions"])
        item = self.item(self.scan(), broken)
        self.assertEqual(item["classification"], "needs-triage")
        self.assertIn("worktree-status-unknown", item["reason_codes"])

    def test_text_report_covers_the_six_sections(self) -> None:
        clean = self.worktree(self.wts / "clean")
        dirty = self.worktree(self.wts / "dirty")
        (dirty / "README.md").write_text("edit\n", encoding="utf-8")
        locked = self.worktree(self.wts / "locked")
        _git(self.repo, "worktree", "lock", str(locked))
        cache = self.root / "cache"
        cache.mkdir()
        (cache / "c.bin").write_bytes(b"c" * 9000)
        self.config(bounded_caches=[{"name": "c", "path": str(cache), "budget_bytes": 4096}])
        data = self.scan()
        report = _run_cli(["report", "--config", str(self.cfg), "--from-scan", str(self.scan_path)])
        self.assertEqual(report.returncode, 0, msg=report.stdout + report.stderr)
        text = report.stdout
        positions = [text.index(f"\n{number}. ") for number in range(1, 7)]
        self.assertEqual(positions, sorted(positions))
        for path in (clean, dirty, locked):
            self.assertIn(self.item(data, path)["id"], text)
        self.assertIn(f"git lock on {locked}", text)
        self.assertIn("exceeds budget", text)
        durable = text[positions[2] : positions[3]]
        self.assertIn("logical=", durable)
        self.assertIn("reclaim=", durable)
        short = _run_cli(["scan", "--config", str(self.cfg), "--no-snapshot", "--text", "--limit", "1"])
        self.assertIn("Disk Hygiene Scan", short.stdout)


if __name__ == "__main__":
    unittest.main()
