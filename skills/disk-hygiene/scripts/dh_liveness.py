"""Liveness collection (active process CWDs, Git locks, grace window, pinned globs)."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

from dh_config import DiskHygieneConfig, matches_any_glob


@dataclass
class ProcessCwd:
    pid: int
    cwd: Path


@dataclass
class LivenessSnapshot:
    process_cwds: list[ProcessCwd] = field(default_factory=list)
    locked_worktrees: set[Path] = field(default_factory=set)
    liveness_degraded: bool = False
    warnings: list[str] = field(default_factory=list)
    now_epoch: float = field(default_factory=time.time)
    _unique_cwds: tuple[Path, ...] | None = field(default=None, init=False, repr=False)

    def unique_cwds(self) -> tuple[Path, ...]:
        if self._unique_cwds is None:
            self._unique_cwds = tuple(dict.fromkeys(entry.cwd for entry in self.process_cwds))
        return self._unique_cwds

    def to_summary(self) -> dict[str, Any]:
        return {
            "active_cwd_count": len(self.process_cwds),
            "locked_worktree_count": len(self.locked_worktrees),
            "liveness_degraded": self.liveness_degraded,
            "warnings": list(self.warnings),
        }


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


def _is_strict_descendant(child: Path, ancestor: Path) -> bool:
    if child == ancestor:
        return False
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False


def _is_related(a: Path, b: Path) -> bool:
    """Return True if a == b, a is ancestor of b, or b is ancestor of a."""
    return _is_same_or_descendant(a, b) or _is_same_or_descendant(b, a)


_HOME_DIR: Path | None = None


def _home_dir() -> Path:
    global _HOME_DIR
    if _HOME_DIR is None:
        _HOME_DIR = _safe_resolve(Path.home())
    return _HOME_DIR


def _cwd_protects_target(target: Path, proc_cwd: Path, watched_roots: list[Path]) -> bool:
    """Return True if a live process at proc_cwd protects target without false positives from / or $HOME."""
    # Process is inside target (or at target): removing target would destroy its live CWD.
    if _is_same_or_descendant(proc_cwd, target):
        return True
    # Target is inside proc_cwd: only protect if proc_cwd itself is strictly inside a watched root
    # (e.g., process CWD is a worktree and target is its build/ subdirectory), never when proc_cwd
    # is '/', '$HOME', a watched root container itself, or an ancestor of a watched root.
    if _is_strict_descendant(target, proc_cwd):
        home = _home_dir()
        if proc_cwd == Path(proc_cwd.anchor) or proc_cwd == home:
            return False
        if any(_is_strict_descendant(proc_cwd, root) for root in watched_roots):
            return True
    return False


def _collect_lsof_cwds(lsof_bin: str | None = None) -> tuple[list[ProcessCwd], bool, list[str]]:
    exe = lsof_bin or shutil.which("lsof")
    if not exe:
        return [], True, ["lsof command not found; active process CWD liveness check degraded"]

    try:
        proc = subprocess.run(
            [exe, "-a", "-d", "cwd", "-Fn"],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return [], True, [f"lsof execution failed; active process CWD liveness check degraded: {exc}"]

    if proc.returncode != 0 and not proc.stdout.strip():
        msg = (proc.stderr or "").strip() or f"exit code {proc.returncode}"
        return [], True, [f"lsof returned non-zero ({msg}); active process CWD liveness check degraded"]

    results: list[ProcessCwd] = []
    current_pid: int | None = None
    self_pid = os.getpid()
    for line in proc.stdout.splitlines():
        if not line:
            continue
        tag, value = line[0], line[1:]
        if tag == "p":
            try:
                current_pid = int(value)
            except ValueError:
                current_pid = None
        elif tag == "n" and current_pid is not None and value:
            if current_pid == self_pid:
                continue
            p = _safe_resolve(Path(value))
            results.append(ProcessCwd(pid=current_pid, cwd=p))
    return results, False, []


def collect_liveness(
    *,
    locked_worktrees: set[Path] | None = None,
    lsof_bin: str | None = None,
    now_epoch: float | None = None,
) -> LivenessSnapshot:
    cwds, degraded, warnings = _collect_lsof_cwds(lsof_bin=lsof_bin)
    resolved_locks = {_safe_resolve(p) for p in (locked_worktrees or set())}
    return LivenessSnapshot(
        process_cwds=cwds,
        locked_worktrees=resolved_locks,
        liveness_degraded=degraded,
        warnings=warnings,
        now_epoch=now_epoch if now_epoch is not None else time.time(),
    )


def evaluate_liveness(
    target: Path,
    liveness: LivenessSnapshot,
    config: DiskHygieneConfig,
    *,
    latest_mtime: float | None = None,
    is_locked_worktree: bool = False,
    check_recent_activity: bool = True,
) -> list[str]:
    """Return all live-protection reason codes applying to target (empty if not live)."""
    reasons: list[str] = []
    resolved = _safe_resolve(target)

    if is_locked_worktree or any(_is_related(resolved, lock_p) for lock_p in liveness.locked_worktrees):
        reasons.append("git-worktree-locked")

    watched = config.watched_roots()
    for proc_cwd in liveness.unique_cwds():
        if _cwd_protects_target(resolved, proc_cwd, watched):
            reasons.append("active-process-cwd")
            break

    matched_pin = matches_any_glob(resolved, config.protected_globs)
    if matched_pin is not None:
        reasons.append("pinned-protected-glob")

    if check_recent_activity and config.thresholds.recent_activity_minutes > 0:
        mtime = latest_mtime
        if mtime is None:
            try:
                mtime = float(os.lstat(resolved).st_mtime)
            except OSError:
                mtime = None
        if mtime is not None and mtime > 0:
            age_seconds = liveness.now_epoch - mtime
            if age_seconds < config.thresholds.recent_activity_minutes * 60:
                reasons.append("recent-activity-grace-window")

    return reasons
