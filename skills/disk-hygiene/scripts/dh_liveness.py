"""Liveness collection (active process CWDs, Git locks, grace window, pinned globs)."""
from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
import shutil
import stat
import subprocess
import time
from typing import Any

from dh_config import DiskHygieneConfig, matches_any_glob
from dh_snapshots import format_iso, from_epoch

REASON_LOCKED = "git-worktree-locked"
REASON_CWD = "active-process-cwd"
REASON_PINNED = "pinned-protected-glob"
REASON_RECENT = "recent-activity-grace-window"


@dataclass
class ProcessCwd:
    pid: int
    cwd: Path
    command: str = ""


@dataclass
class LivenessSnapshot:
    process_cwds: list[ProcessCwd] = field(default_factory=list)
    locked_worktrees: set[Path] = field(default_factory=set)
    liveness_degraded: bool = False
    warnings: list[str] = field(default_factory=list)
    now_epoch: float = field(default_factory=time.time)
    # Registered checkout path -> (repository identity, is linked worktree)
    checkouts: dict[Path, tuple[Path, bool]] = field(default_factory=dict)
    _by_cwd: dict[Path, list[ProcessCwd]] | None = field(default=None, init=False, repr=False)

    def processes_by_cwd(self) -> dict[Path, list[ProcessCwd]]:
        if self._by_cwd is None:
            self._by_cwd = {}
            for entry in self.process_cwds:
                self._by_cwd.setdefault(entry.cwd, []).append(entry)
        return self._by_cwd

    def register_checkout(self, path: Path, repo: Path, *, linked: bool) -> None:
        self.checkouts[path] = (repo, linked)

    def checkout_of(self, path: Path) -> Path | None:
        """Return the innermost registered checkout containing path."""
        if not self.checkouts:
            return None
        for candidate in (path, *path.parents):
            if candidate in self.checkouts:
                return candidate
        return None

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


def _is_linked_checkout_on_disk(checkout: Path) -> bool:
    """A linked worktree has a regular .git file; a registered but deleted one has no path at all."""
    try:
        return stat.S_ISREG(os.lstat(checkout / ".git").st_mode)
    except OSError:
        return not os.path.lexists(checkout)


def _is_separate_nested_worktree(target: Path, proc_cwd: Path, liveness: LivenessSnapshot) -> bool:
    """Return True if target belongs to a linked worktree nested below proc_cwd's own checkout.

    `<repo>/.claude/worktrees/x` is its own checkout: work in `<repo>` does not use it.
    Both must be registered to the same repository; anything less keeps the protection.
    """
    target_checkout = liveness.checkout_of(target)
    cwd_checkout = liveness.checkout_of(proc_cwd)
    if target_checkout is None or cwd_checkout is None:
        return False
    target_repo, linked = liveness.checkouts[target_checkout]
    return (
        linked
        and target_repo == liveness.checkouts[cwd_checkout][0]
        and _is_strict_descendant(target_checkout, proc_cwd)
        and _is_linked_checkout_on_disk(target_checkout)
    )


def _cwd_protects_target(
    target: Path, proc_cwd: Path, watched_roots: list[Path], liveness: LivenessSnapshot
) -> bool:
    """Return True if a live process at proc_cwd protects target without false positives from / or $HOME."""
    # Process is inside target (or at target): removing target would destroy its live CWD.
    if _is_same_or_descendant(proc_cwd, target):
        return True
    # Target is inside proc_cwd: only protect if proc_cwd itself is strictly inside a watched root
    # or a registered checkout (e.g., process CWD is a worktree and target is its build/
    # subdirectory), never when proc_cwd is '/', '$HOME', a watched root container itself, or an
    # ancestor of a watched root.
    if _is_strict_descendant(target, proc_cwd):
        home = _home_dir()
        if proc_cwd == Path(proc_cwd.anchor) or proc_cwd == home:
            return False
        if liveness.checkout_of(proc_cwd) is not None or any(
            _is_strict_descendant(proc_cwd, root) for root in watched_roots
        ):
            return not _is_separate_nested_worktree(target, proc_cwd, liveness)
    return False


def _collect_lsof_cwds(lsof_bin: str | None = None) -> tuple[list[ProcessCwd], bool, list[str]]:
    exe = lsof_bin or shutil.which("lsof")
    if not exe:
        return [], True, ["lsof command not found; active process CWD liveness check degraded"]

    try:
        proc = subprocess.run(
            [exe, "-a", "-d", "cwd", "-Fcn"],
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
    command = ""
    self_pid = os.getpid()
    for line in proc.stdout.splitlines():
        if not line:
            continue
        tag, value = line[0], line[1:]
        if tag == "p":
            try:
                current_pid, command = int(value), ""
            except ValueError:
                current_pid = None
        elif tag == "c":
            command = value
        elif tag == "n" and current_pid is not None and value:
            if current_pid == self_pid:
                continue
            p = _safe_resolve(Path(value))
            results.append(ProcessCwd(pid=current_pid, cwd=p, command=command))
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


@dataclass
class Protection:
    """Why a target is live-protected; `sources` names what the user can close, unlock or wait for."""

    reasons: list[str] = field(default_factory=list)
    sources: list[dict[str, Any]] = field(default_factory=list)


def explain_liveness(
    target: Path,
    liveness: LivenessSnapshot,
    config: DiskHygieneConfig,
    *,
    latest_mtime: float | None = None,
    is_locked_worktree: bool = False,
    check_recent_activity: bool = True,
) -> Protection:
    """Return all live-protection reason codes applying to target, with their sources."""
    found = Protection()
    resolved = _safe_resolve(target)

    locks = sorted(str(p) for p in liveness.locked_worktrees if _is_related(resolved, p))
    if is_locked_worktree or locks:
        found.reasons.append(REASON_LOCKED)
        found.sources.extend(
            {"reason": REASON_LOCKED, "worktree": lock} for lock in (locks or [str(resolved)])
        )

    watched = config.watched_roots()
    holders = [
        proc
        for proc_cwd, procs in liveness.processes_by_cwd().items()
        if _cwd_protects_target(resolved, proc_cwd, watched, liveness)
        for proc in procs
    ]
    if holders:
        found.reasons.append(REASON_CWD)
        found.sources.extend(
            {"reason": REASON_CWD, "pid": proc.pid, "command": proc.command, "cwd": str(proc.cwd)}
            for proc in sorted(holders, key=lambda proc: proc.pid)
        )

    matched_pin = matches_any_glob(resolved, config.protected_globs)
    if matched_pin is not None:
        found.reasons.append(REASON_PINNED)
        found.sources.append({"reason": REASON_PINNED, "glob": matched_pin})

    if check_recent_activity and config.thresholds.recent_activity_minutes > 0:
        mtime = latest_mtime
        if mtime is None:
            try:
                mtime = float(os.lstat(resolved).st_mtime)
            except OSError:
                mtime = None
        if mtime is not None and mtime > 0:
            window = config.thresholds.recent_activity_minutes * 60
            if liveness.now_epoch - mtime < window:
                found.reasons.append(REASON_RECENT)
                found.sources.append(
                    {
                        "reason": REASON_RECENT,
                        "last_activity_at": format_iso(from_epoch(mtime)),
                        "protected_until": format_iso(from_epoch(mtime + window)),
                    }
                )

    return found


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
    return explain_liveness(
        target,
        liveness,
        config,
        latest_mtime=latest_mtime,
        is_locked_worktree=is_locked_worktree,
        check_recent_activity=check_recent_activity,
    ).reasons
