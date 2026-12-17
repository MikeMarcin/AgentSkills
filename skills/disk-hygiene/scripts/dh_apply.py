"""Fail-closed plan executor with plan_hash verification and immediate precondition re-checks."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import hmac
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
from typing import Any

from dh_config import DiskHygieneConfig, matches_any_glob
from dh_liveness import LivenessSnapshot, collect_liveness, evaluate_liveness
from dh_orphans import inspect_unregistered_dir
from dh_plan import (
    PLAN_SCHEMA,
    capture_target_identity,
    compute_plan_hash,
    containment_errors,
    empty_parent_candidates,
    is_bounded_cache_path,
    is_watched_repo,
)
from dh_salvage import SalvageError, create_salvage_bundle
from dh_snapshots import format_iso, parse_iso, utc_now
from dh_worktrees import (
    GIT_WORKERS,
    _discover_git_dirs,
    _git_common_dir,
    _git_is_merged,
    _git_status_counts,
    _parse_worktree_porcelain,
    _resolve_default_ref,
)

APPLY_SCHEMA = "disk-hygiene.apply.v1"
# Git deletes the files itself; killing it midway through a huge build tree leaves half a worktree.
WORKTREE_REMOVE_TIMEOUT = 3600.0


class ApplyError(Exception):
    """Structured fail-closed apply error (before executing any mutations)."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
            },
        }
        if self.details:
            payload["error"]["details"] = self.details
        return payload


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _is_same_or_descendant(child: Path, ancestor: Path) -> bool:
    if child == ancestor:
        return True
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False


def _run_git_mut(cwd: Path, args: list[str], *, timeout: float = 60.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def _run_git_ro(cwd: Path, args: list[str], *, timeout: float = 15.0) -> subprocess.CompletedProcess[str] | None:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        return subprocess.run(
            ["git", "--no-optional-locks", "-C", str(cwd), *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None


def _latest_mtime_no_follow(target: Path) -> float | None:
    """Compute latest mtime within target without ever following symlinks."""
    try:
        st = os.lstat(target)
    except OSError:
        return None
    if stat.S_ISLNK(st.st_mode):
        return float(st.st_mtime)
    latest = float(st.st_mtime)
    if not stat.S_ISDIR(st.st_mode):
        return latest
    stack = [target]
    while stack:
        cur = stack.pop()
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    try:
                        est = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if est.st_mtime > latest:
                        latest = float(est.st_mtime)
                    if stat.S_ISDIR(est.st_mode):
                        stack.append(Path(entry.path))
        except OSError:
            continue
    return latest


def _query_repo_worktrees(repo_root: Path) -> tuple[list[dict[str, Any]], str | None]:
    """Return (parsed porcelain entries with resolved paths, default_ref) for repo_root."""
    proc = _run_git_ro(repo_root, ["worktree", "list", "--porcelain"])
    if proc is None or proc.returncode != 0:
        return [], None
    entries = _parse_worktree_porcelain(proc.stdout)
    main_branch = entries[0].get("branch") if entries else None
    default_ref = _resolve_default_ref(repo_root, main_branch)
    for idx, entry in enumerate(entries):
        entry["resolved_path"] = _safe_resolve(entry["path"])
        entry["is_main"] = idx == 0 and not entry["bare"]
    return entries, default_ref


def _collect_all_registered_worktrees(config: DiskHygieneConfig) -> set[Path]:
    """Re-query every repository under config.repo_roots for the checkouts it registers now."""
    candidates = _discover_git_dirs(config.repo_roots)
    with ThreadPoolExecutor(max_workers=GIT_WORKERS) as pool:
        commons = pool.map(_git_common_dir, candidates)
        seeds = {common: cand for common, cand in zip(commons, candidates) if common is not None}
        listings = pool.map(lambda seed: _run_git_ro(seed, ["worktree", "list", "--porcelain"]), seeds.values())
        return {
            _safe_resolve(entry["path"])
            for proc in listings
            if proc is not None and proc.returncode == 0
            for entry in _parse_worktree_porcelain(proc.stdout)
        }


def load_and_verify_plan(plan_path: Path, approve_plan: str | None) -> dict[str, Any]:
    """Load plan JSON and fail closed unless plan_hash is intact and matches --approve-plan."""
    if not plan_path.is_file():
        raise ApplyError("plan_not_found", f"Plan file not found: {plan_path}")
    try:
        plan_data = json.loads(plan_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ApplyError("invalid_plan", f"Failed to parse plan JSON at {plan_path}: {exc}") from exc

    if not isinstance(plan_data, dict) or plan_data.get("schema") != PLAN_SCHEMA:
        raise ApplyError("invalid_plan", f"Unsupported or missing plan schema; expected {PLAN_SCHEMA!r}.")

    recorded_hash = plan_data.get("plan_hash")
    if not isinstance(recorded_hash, str) or not recorded_hash.strip():
        raise ApplyError("invalid_plan", "Plan file is missing 'plan_hash'.")

    recomputed = compute_plan_hash(plan_data)
    if not hmac.compare_digest(recorded_hash.strip(), recomputed):
        raise ApplyError(
            "plan_tampered",
            "Plan file contents do not match its recorded plan_hash; regenerate the plan before applying.",
            details={"recorded_plan_hash": recorded_hash, "computed_plan_hash": recomputed},
        )

    if not approve_plan or not approve_plan.strip():
        raise ApplyError(
            "approval_required",
            "Refusing to mutate without explicit --approve-plan HASH matching the plan's plan_hash.",
            details={"expected_plan_hash": recomputed},
        )

    if not hmac.compare_digest(approve_plan.strip(), recomputed):
        raise ApplyError(
            "plan_hash_mismatch",
            "Provided --approve-plan hash does not match the plan's canonical plan_hash; zero mutations performed.",
            details={"provided": approve_plan.strip(), "expected": recomputed},
        )

    return plan_data


def _remove_path_permanently(target: Path) -> None:
    """Permanently delete a verified file or directory without following symlinks."""
    st = os.lstat(target)
    if stat.S_ISLNK(st.st_mode):
        raise RuntimeError(f"Refusing to follow symlink at removal time: {target}")
    if stat.S_ISDIR(st.st_mode):
        resolved_target = target.resolve()

        def _handle_readonly(func: Any, path_str: str, _exc: Any) -> None:
            p = Path(path_str)
            p.resolve().relative_to(resolved_target)
            for candidate in (p.parent, p):
                try:
                    os.chmod(candidate, os.lstat(candidate).st_mode | stat.S_IWUSR | stat.S_IXUSR)
                except OSError:
                    pass
            func(path_str)

        if sys.version_info >= (3, 12):
            shutil.rmtree(target, onexc=_handle_readonly)
        else:
            shutil.rmtree(target, onerror=_handle_readonly)
    else:
        target.unlink()


def _reverify_action_preconditions(
    action: dict[str, Any],
    config: DiskHygieneConfig,
    *,
    pruned_repos: set[Path],
) -> tuple[list[str], dict[str, Any]]:
    """Immediately re-verify every safety precondition before executing an action."""
    blocking: list[str] = []
    context: dict[str, Any] = {}

    act_type = action["action"]
    target = Path(action["path"])
    pre = action.get("preconditions") or {}
    expected_id = action.get("target_identity") or {}
    repo_root = Path(action["repo_root"]) if action.get("repo_root") else None
    worktree_path = Path(action["worktree_path"]) if action.get("worktree_path") else None
    now_dt = utc_now()
    now_epoch = now_dt.timestamp()

    # 1. Fresh liveness + repo worktree lock snapshot
    liveness = collect_liveness(now_epoch=now_epoch)
    context["liveness_degraded"] = liveness.liveness_degraded
    context["liveness_warnings"] = list(liveness.warnings)

    wt_entry: dict[str, Any] | None = None
    default_ref: str | None = None
    repo_entries: list[dict[str, Any]] = []
    if repo_root is not None and repo_root.is_dir():
        repo_entries, default_ref = _query_repo_worktrees(repo_root)
        # Fresh registrations only: without them a parent CWD keeps protecting nested worktrees.
        repo_key = _safe_resolve(repo_root)
        for idx, entry in enumerate(repo_entries):
            liveness.register_checkout(entry["resolved_path"], repo_key, linked=idx > 0)
            if entry["locked"]:
                liveness.locked_worktrees.add(entry["resolved_path"])
            if entry["resolved_path"] == _safe_resolve(target) or str(entry["path"]) == str(target):
                wt_entry = entry
    context["wt_entry"] = wt_entry
    context["default_ref"] = default_ref
    context["repo_entries"] = repo_entries
    context["liveness"] = liveness

    # 2. Hard bounded-cache refusal (always enforced regardless of plan flags)
    if is_bounded_cache_path(target, config):
        blocking.append("bounded_cache_refused")

    # 3. Watched-root containment & symlink-escape re-check
    expect_exists = act_type != "git-worktree-prune"
    all_checkouts: set[Path] = set()
    if act_type not in {"git-worktree-prune", "archive-and-remove"}:
        all_checkouts = _collect_all_registered_worktrees(config)
    registered_worktrees: list[Path] = []
    if repo_root is not None and is_watched_repo(repo_root, config):
        registered_worktrees = [entry["resolved_path"] for entry in repo_entries[1:]]
    blocking.extend(
        containment_errors(
            act_type, target, action.get("repo_root"), config, registered_worktrees, all_checkouts
        )
    )

    # 4. Target identity (st_dev, st_ino, kind) re-check
    current_id = capture_target_identity(target)
    context["current_identity"] = current_id
    if pre.get("require_identity_match", True):
        if expected_id.get("exists"):
            if not current_id["exists"]:
                blocking.append("target_missing")
            elif (
                current_id["dev"] != expected_id.get("dev")
                or current_id["ino"] != expected_id.get("ino")
                or current_id["kind"] != expected_id.get("kind")
            ):
                blocking.append("identity_changed")
        else:
            if current_id["exists"]:
                blocking.append("target_unexpectedly_exists")

    # 5. Fresh liveness re-check (CWD, Git lock, pinned glob, recent activity)
    is_locked = bool(wt_entry["locked"]) if wt_entry is not None else False
    check_recent = act_type not in {"git-worktree-prune", "reap-expired-salvage"}
    latest_mtime = _latest_mtime_no_follow(target) if (expect_exists and current_id["exists"] and current_id["kind"] != "symlink") else None
    live_reasons = evaluate_liveness(
        target,
        liveness,
        config,
        latest_mtime=latest_mtime,
        is_locked_worktree=is_locked,
        check_recent_activity=check_recent,
    )
    if live_reasons:
        blocking.append("live_protected")
        blocking.extend(live_reasons)

    # 6. Action-specific Git and domain preconditions
    if act_type == "git-worktree-prune":
        already_pruned = repo_root is not None and _safe_resolve(repo_root) in pruned_repos
        if wt_entry is None:
            if not already_pruned:
                blocking.append("worktree_not_registered")
            else:
                context["already_pruned_in_batch"] = True
        else:
            if wt_entry.get("is_main"):
                blocking.append("main_worktree_refused")
            if wt_entry.get("locked"):
                blocking.append("git-worktree-locked")
            if not wt_entry.get("prunable") and target.exists():
                blocking.append("worktree_not_missing")

    elif act_type in {"git-worktree-remove", "salvage-and-remove-worktree"}:
        if repo_root is None or not repo_root.is_dir():
            blocking.append("missing_repo_root")
        if wt_entry is None:
            blocking.append("worktree_not_registered")
        else:
            if wt_entry.get("is_main"):
                blocking.append("main_worktree_refused")
            if wt_entry.get("locked"):
                blocking.append("git-worktree-locked")

        if act_type == "git-worktree-remove" and current_id["exists"] and current_id["kind"] == "dir":
            allow_dirty = bool(action.get("allow_dirty", False))
            if not allow_dirty or pre.get("require_git_clean"):
                counts = _git_status_counts(target)
                if counts is None:
                    blocking.append("worktree_status_unknown")
                elif any(counts):
                    blocking.append("worktree_became_dirty")
            if not allow_dirty or pre.get("require_git_merged"):
                head_sha = wt_entry.get("head_sha") if wt_entry else None
                merged = _git_is_merged(repo_root, head_sha, default_ref) if repo_root else None
                if merged is not True:
                    blocking.append("worktree_not_merged")

    elif act_type == "remove-build-dir":
        if target.name == ".git":
            blocking.append("unsafe_git_dir_refused")
        if worktree_path is not None:
            if not _is_same_or_descendant(_safe_resolve(target), _safe_resolve(worktree_path)):
                blocking.append("outside_worktree_root")
            # Re-check if parent worktree is locked
            if any(_is_same_or_descendant(_safe_resolve(worktree_path), lp) for lp in liveness.locked_worktrees):
                blocking.append("git-worktree-locked")

    elif act_type == "reap-expired-salvage":
        manifest_path = target / "manifest.json"
        if not manifest_path.is_file() or manifest_path.is_symlink():
            blocking.append("salvage_manifest_missing")
        else:
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                exp_raw = manifest.get("expires_at")
                exp_dt = parse_iso(exp_raw) if isinstance(exp_raw, str) else None
                if exp_dt is None or exp_dt.timestamp() >= now_epoch:
                    blocking.append("salvage_not_expired")
            except (OSError, json.JSONDecodeError):
                blocking.append("salvage_manifest_invalid")

    elif act_type == "remove-dir" and pre.get("require_unregistered_orphan"):
        res_target = _safe_resolve(target)
        if any(_is_same_or_descendant(reg, res_target) or _is_same_or_descendant(res_target, reg) for reg in all_checkouts):
            blocking.append("registered_worktree_detected")
        if inspect_unregistered_dir(target).evidence is None:
            blocking.append("orphan_evidence_missing")

    elif act_type == "archive-and-remove":
        if config.cold_archive is None:
            blocking.append("cold_archive_not_configured")

    return list(dict.fromkeys(blocking)), context


def _remove_empty_parents(
    action: dict[str, Any], config: DiskHygieneConfig, liveness: LivenessSnapshot
) -> list[str]:
    """Remove the approved parents a removal left empty; os.rmdir refuses anything else."""
    approved = set(action.get("remove_if_empty") or [])
    repo_root = Path(action["repo_root"]) if action.get("repo_root") else None
    occupied = liveness.processes_by_cwd()
    removed: list[str] = []
    for parent in empty_parent_candidates(Path(action["path"]), repo_root, config):
        if (
            str(parent) not in approved
            or parent in occupied
            or _safe_resolve(parent) != parent
            or is_bounded_cache_path(parent, config)
            or matches_any_glob(parent, config.protected_globs) is not None
        ):
            break
        try:
            os.rmdir(parent)
        except OSError:
            break
        removed.append(str(parent))
    return removed


def execute_plan(
    *,
    plan_data: dict[str, Any],
    config: DiskHygieneConfig,
) -> dict[str, Any]:
    """Execute an already hash-verified plan with immediate per-action precondition re-checks."""
    results: list[dict[str, Any]] = []
    pruned_repos: set[Path] = set()
    applied_count = 0
    blocked_count = 0
    failed_count = 0
    total_estimated_reclaimed = 0

    for action in plan_data.get("actions", []):
        act_id = action["action_id"]
        act_type = action["action"]
        target = Path(action["path"])
        repo_root = Path(action["repo_root"]) if action.get("repo_root") else None

        blocking, ctx = _reverify_action_preconditions(action, config, pruned_repos=pruned_repos)
        if blocking:
            blocked_count += 1
            results.append(
                {
                    "action_id": act_id,
                    "action": act_type,
                    "item_id": action["item_id"],
                    "path": str(target),
                    "status": "blocked",
                    "blocking_preconditions": blocking,
                    "liveness_degraded": ctx.get("liveness_degraded", False),
                }
            )
            continue

        est_bytes = int((action.get("estimated_bytes") or {}).get("reclaimable_bytes", 0))
        entry_result: dict[str, Any] = {
            "action_id": act_id,
            "action": act_type,
            "item_id": action["item_id"],
            "path": str(target),
            "status": "applied",
            "estimated_reclaim_bytes": est_bytes,
        }

        try:
            if act_type == "git-worktree-prune":
                assert repo_root is not None
                resolved_repo = _safe_resolve(repo_root)
                if ctx.get("already_pruned_in_batch"):
                    entry_result["details"] = {"already_pruned_in_batch": True}
                else:
                    proc = _run_git_mut(repo_root, ["worktree", "prune", "--verbose"])
                    if proc.returncode != 0:
                        raise RuntimeError(proc.stderr.strip() or f"git worktree prune exited {proc.returncode}")
                    pruned_repos.add(resolved_repo)
                    entry_result["details"] = {"git_output": (proc.stdout + proc.stderr).strip()}
                # Confirm registration is gone
                after_entries, _ = _query_repo_worktrees(repo_root)
                if any(e["resolved_path"] == _safe_resolve(target) or str(e["path"]) == str(target) for e in after_entries):
                    raise RuntimeError(f"Worktree entry still listed after git worktree prune: {target}")

            elif act_type == "git-worktree-remove":
                assert repo_root is not None
                cmd = ["worktree", "remove"]
                if action.get("allow_dirty"):
                    cmd.append("--force")
                cmd.append(str(target))
                proc = _run_git_mut(repo_root, cmd, timeout=WORKTREE_REMOVE_TIMEOUT)
                if proc.returncode != 0:
                    raise RuntimeError(proc.stderr.strip() or f"git worktree remove exited {proc.returncode}")
                details: dict[str, Any] = {}
                branch = action.get("branch")
                if action.get("delete_merged_branch") and branch:
                    # Strictly safe -d (merged-only), NEVER -D
                    bproc = _run_git_mut(repo_root, ["branch", "-d", branch])
                    details["branch"] = branch
                    details["branch_deleted"] = bproc.returncode == 0
                    if bproc.returncode != 0:
                        details["branch_delete_note"] = bproc.stderr.strip()
                if details:
                    entry_result["details"] = details

            elif act_type == "salvage-and-remove-worktree":
                assert repo_root is not None
                wt_entry = ctx["wt_entry"]
                salvage_info = create_salvage_bundle(
                    repo_root=repo_root,
                    repo_name=repo_root.name,
                    wt_path=target,
                    branch=wt_entry.get("branch") if wt_entry else action.get("branch"),
                    head_sha=wt_entry.get("head_sha") if wt_entry else None,
                    default_ref=ctx.get("default_ref"),
                    config=config,
                )
                # Only remove worktree AFTER salvage creation & SHA-256 verification succeeded
                proc = _run_git_mut(
                    repo_root,
                    ["worktree", "remove", "--force", str(target)],
                    timeout=WORKTREE_REMOVE_TIMEOUT,
                )
                if proc.returncode != 0:
                    raise RuntimeError(
                        f"Salvage bundle saved at {salvage_info['salvage_dir']} but git worktree remove failed: "
                        f"{proc.stderr.strip()}"
                    )
                entry_result["salvage"] = salvage_info

            elif act_type in {"remove-dir", "remove-build-dir", "reap-expired-salvage"}:
                _remove_path_permanently(target)

            elif act_type == "archive-and-remove":
                from dh_archive import execute_archive_and_remove

                archive_res = execute_archive_and_remove(
                    target=target,
                    category=action["category"],
                    strip_builds=bool(action.get("strip_builds", False)),
                    estimated_reclaim_bytes=est_bytes,
                    config=config,
                    repo_root=repo_root,
                )
                entry_result["archive"] = archive_res

            else:
                raise RuntimeError(f"Unsupported action type: {act_type!r}")

            removed_parents = _remove_empty_parents(action, config, ctx["liveness"])
            if removed_parents:
                entry_result["removed_empty_parents"] = removed_parents
            applied_count += 1
            total_estimated_reclaimed += est_bytes
            results.append(entry_result)

        except Exception as exc:
            failed_count += 1
            err_code = getattr(exc, "code", "execution_failed")
            results.append(
                {
                    "action_id": act_id,
                    "action": act_type,
                    "item_id": action["item_id"],
                    "path": str(target),
                    "status": "failed",
                    "error": {
                        "code": err_code,
                        "message": str(exc),
                    },
                }
            )

    all_ok = blocked_count == 0 and failed_count == 0
    return {
        "ok": all_ok,
        "schema": APPLY_SCHEMA,
        "applied_at": format_iso(utc_now()),
        "plan_hash": plan_data["plan_hash"],
        "summary": {
            "total": len(plan_data.get("actions", [])),
            "applied": applied_count,
            "blocked": blocked_count,
            "failed": failed_count,
            "estimated_reclaim_bytes": total_estimated_reclaimed,
        },
        "results": results,
    }
