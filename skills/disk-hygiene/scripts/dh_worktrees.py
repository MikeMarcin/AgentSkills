"""Size-independent Git worktree inventory and unregistered orphan directory discovery."""
from __future__ import annotations

from dataclasses import dataclass, field
import fnmatch
import os
from pathlib import Path
import subprocess
from typing import Any

from dh_apfs import SizeReport, measure_path
from dh_config import DiskHygieneConfig, ProjectConfig, load_project_config
from dh_liveness import LivenessSnapshot, evaluate_liveness

SKIP_DISCOVERY_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "target",
    "build",
    "dist",
    ".cargo",
}


@dataclass
class BuildDirInfo:
    path: Path
    rel_path: str
    worktree_path: Path
    repo_root: Path
    size: SizeReport
    latest_mtime: float
    live_reasons: list[str] = field(default_factory=list)
    is_ignored: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "rel_path": self.rel_path,
            "worktree_path": str(self.worktree_path),
            "repo_root": str(self.repo_root),
            "is_ignored": self.is_ignored,
            "latest_mtime": self.latest_mtime,
            "live_protected": bool(self.live_reasons),
            "live_reasons": list(self.live_reasons),
            **self.size.to_dict(),
        }


@dataclass
class WorktreeRecord:
    repo_root: Path
    repo_name: str
    common_dir: Path
    origin_url: str | None
    path: Path
    is_main: bool
    head_sha: str | None
    branch: str | None
    detached: bool
    bare: bool
    missing: bool
    prunable: bool
    prunable_reason: str | None
    locked: bool
    locked_reason: str | None
    merged_into_default: bool | None
    modified: int
    untracked: int
    ahead: int | None
    behind: int | None
    last_commit_at: str | None
    size: SizeReport
    live_reasons: list[str] = field(default_factory=list)
    build_dirs: list[BuildDirInfo] = field(default_factory=list)

    @property
    def live_protected(self) -> bool:
        return bool(self.live_reasons)

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo": self.repo_name,
            "repo_root": str(self.repo_root),
            "common_dir": str(self.common_dir),
            "origin_url": self.origin_url,
            "path": str(self.path),
            "is_main": self.is_main,
            "head_sha": self.head_sha,
            "branch": self.branch,
            "detached": self.detached,
            "bare": self.bare,
            "missing": self.missing,
            "prunable": self.prunable,
            "prunable_reason": self.prunable_reason,
            "locked": self.locked,
            "locked_reason": self.locked_reason,
            "merged_into_default": self.merged_into_default,
            "modified": self.modified,
            "untracked": self.untracked,
            "ahead": self.ahead,
            "behind": self.behind,
            "last_commit_at": self.last_commit_at,
            "live_protected": self.live_protected,
            "live_reasons": list(self.live_reasons),
            **self.size.to_dict(),
            "build_dirs": [b.to_dict() for b in self.build_dirs],
        }


@dataclass
class RepoInventory:
    repo_root: Path
    repo_name: str
    common_dir: Path
    origin_url: str | None
    default_ref: str | None
    project_config: ProjectConfig | None
    worktrees: list[WorktreeRecord] = field(default_factory=list)


@dataclass
class OrphanWorktreeDir:
    path: Path
    parent_root: Path
    size: SizeReport
    live_reasons: list[str] = field(default_factory=list)

    @property
    def live_protected(self) -> bool:
        return bool(self.live_reasons)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "parent_root": str(self.parent_root),
            "live_protected": self.live_protected,
            "live_reasons": list(self.live_reasons),
            **self.size.to_dict(),
        }


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _run_git(cwd: Path, args: list[str], *, timeout: float = 15.0) -> subprocess.CompletedProcess[str] | None:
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


def _git_common_dir(repo_dir: Path) -> Path | None:
    proc = _run_git(repo_dir, ["rev-parse", "--git-common-dir"])
    if proc is None or proc.returncode != 0:
        return None
    raw = proc.stdout.strip()
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = repo_dir / p
    return _safe_resolve(p)


def _git_origin_url(repo_dir: Path) -> str | None:
    proc = _run_git(repo_dir, ["remote", "get-url", "origin"])
    if proc is None or proc.returncode != 0:
        return None
    val = proc.stdout.strip()
    return val or None


def _resolve_default_ref(repo_dir: Path, main_branch: str | None) -> str | None:
    proc = _run_git(repo_dir, ["symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"])
    if proc is not None and proc.returncode == 0:
        ref = proc.stdout.strip()
        if ref:
            return ref
    for candidate in ("refs/heads/main", "refs/heads/master"):
        check = _run_git(repo_dir, ["show-ref", "--verify", "--quiet", candidate])
        if check is not None and check.returncode == 0:
            return candidate
    if main_branch:
        candidate = f"refs/heads/{main_branch}"
        check = _run_git(repo_dir, ["show-ref", "--verify", "--quiet", candidate])
        if check is not None and check.returncode == 0:
            return candidate
    return None


def _parse_worktree_porcelain(stdout: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for raw_line in stdout.splitlines():
        line = raw_line.strip()
        if not line:
            if current is not None:
                entries.append(current)
                current = None
            continue
        if line.startswith("worktree "):
            if current is not None:
                entries.append(current)
            current = {
                "path": Path(line[len("worktree ") :]),
                "head_sha": None,
                "branch": None,
                "detached": False,
                "bare": False,
                "locked": False,
                "locked_reason": None,
                "prunable": False,
                "prunable_reason": None,
            }
        elif current is not None:
            if line.startswith("HEAD "):
                current["head_sha"] = line[len("HEAD ") :].strip()
            elif line.startswith("branch "):
                ref = line[len("branch ") :].strip()
                prefix = "refs/heads/"
                current["branch"] = ref[len(prefix) :] if ref.startswith(prefix) else ref
            elif line == "detached":
                current["detached"] = True
            elif line == "bare":
                current["bare"] = True
            elif line == "locked":
                current["locked"] = True
            elif line.startswith("locked "):
                current["locked"] = True
                current["locked_reason"] = line[len("locked ") :].strip() or None
            elif line == "prunable":
                current["prunable"] = True
            elif line.startswith("prunable "):
                current["prunable"] = True
                current["prunable_reason"] = line[len("prunable ") :].strip() or None
    if current is not None:
        entries.append(current)
    return entries


def _git_status_counts(wt_path: Path) -> tuple[int, int]:
    proc = _run_git(wt_path, ["status", "--porcelain"])
    if proc is None or proc.returncode != 0:
        return 0, 0
    modified = 0
    untracked = 0
    for line in proc.stdout.splitlines():
        if not line:
            continue
        if line.startswith("??"):
            untracked += 1
        else:
            modified += 1
    return modified, untracked


def _git_last_commit_at(wt_path: Path) -> str | None:
    proc = _run_git(wt_path, ["log", "-1", "--format=%cI", "HEAD"])
    if proc is None or proc.returncode != 0:
        return None
    val = proc.stdout.strip()
    return val or None


def _git_is_merged(repo_dir: Path, head_sha: str | None, default_ref: str | None) -> bool | None:
    if not head_sha or not default_ref:
        return None
    proc = _run_git(repo_dir, ["merge-base", "--is-ancestor", head_sha, default_ref])
    if proc is None:
        return None
    if proc.returncode == 0:
        return True
    if proc.returncode == 1:
        return False
    return None


def _git_ahead_behind(repo_dir: Path, head_sha: str | None, default_ref: str | None) -> tuple[int | None, int | None]:
    if not head_sha or not default_ref:
        return None, None
    proc = _run_git(repo_dir, ["rev-list", "--left-right", "--count", f"{default_ref}...{head_sha}"])
    if proc is None or proc.returncode != 0:
        return None, None
    parts = proc.stdout.strip().split()
    if len(parts) != 2:
        return None, None
    try:
        behind = int(parts[0])
        ahead = int(parts[1])
        return ahead, behind
    except ValueError:
        return None, None


def _git_ignored_set(wt_path: Path, rel_paths: list[str]) -> set[str]:
    """Batch-query git check-ignore for a worktree's candidate relative paths."""
    if not rel_paths:
        return set()
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(wt_path), "check-ignore", "--stdin", "-z"],
            input="\0".join(rel_paths) + "\0",
            env=env,
            capture_output=True,
            text=True,
            timeout=15.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    if proc.returncode not in (0, 1):
        return set()
    return {item for item in proc.stdout.split("\0") if item}


def _discover_build_dirs(
    wt_path: Path,
    repo_root: Path,
    config: DiskHygieneConfig,
    project_cfg: ProjectConfig | None,
    liveness: LivenessSnapshot,
    *,
    is_locked: bool,
) -> list[BuildDirInfo]:
    if not wt_path.is_dir():
        return []
    patterns = list(config.build_dir_patterns)
    declared_project: set[str] = set()
    if project_cfg is not None:
        for pat in project_cfg.build_dirs:
            declared_project.add(pat)
            if pat not in patterns:
                patterns.append(pat)

    found: list[BuildDirInfo] = []
    seen: set[Path] = set()

    # Check direct children and explicit relative pattern paths (e.g. build/dev)
    candidates: list[tuple[Path, str, bool]] = []
    try:
        with os.scandir(wt_path) as it:
            for entry in it:
                if not entry.is_dir(follow_symlinks=False):
                    continue
                name = entry.name
                if name == ".git":
                    continue
                for pat in patterns:
                    if "/" not in pat and fnmatch.fnmatch(name, pat):
                        candidates.append((Path(entry.path), name, pat in declared_project))
                        break
    except OSError:
        return []

    for pat in patterns:
        if "/" in pat:
            for match in wt_path.glob(pat):
                if match.is_dir() and not match.is_symlink():
                    try:
                        rel = str(match.relative_to(wt_path))
                    except ValueError:
                        continue
                    candidates.append((match, rel, pat in declared_project))

    ignored_rels = _git_ignored_set(wt_path, [rel for _, rel, _ in candidates])
    for cand_path, rel_path, from_project in candidates:
        resolved = _safe_resolve(cand_path)
        if resolved in seen:
            continue
        ignored = rel_path in ignored_rels
        if not ignored and not from_project:
            continue
        seen.add(resolved)
        sz = measure_path(resolved)
        live_reasons = evaluate_liveness(
            resolved,
            liveness,
            config,
            latest_mtime=sz.latest_mtime,
            is_locked_worktree=is_locked,
            check_recent_activity=True,
        )
        found.append(
            BuildDirInfo(
                path=resolved,
                rel_path=rel_path,
                worktree_path=wt_path,
                repo_root=repo_root,
                size=sz,
                latest_mtime=sz.latest_mtime,
                live_reasons=live_reasons,
                is_ignored=ignored,
            )
        )
    return found


def _discover_git_dirs(repo_roots: tuple[Path, ...], max_depth: int = 4) -> list[Path]:
    """Find directories containing a .git dir or .git file under configured repo_roots."""
    found: list[Path] = []
    for root in repo_roots:
        if not root.is_dir():
            continue
        stack: list[tuple[Path, int]] = [(root, 0)]
        while stack:
            current, depth = stack.pop()
            git_marker = current / ".git"
            if git_marker.exists():
                found.append(current)
                # Do not descend into source trees, except check well-known nested worktree dirs
                continue
            if depth >= max_depth:
                continue
            try:
                with os.scandir(current) as it:
                    for entry in it:
                        if not entry.is_dir(follow_symlinks=False):
                            continue
                        if entry.name in SKIP_DISCOVERY_DIRS:
                            continue
                        stack.append((Path(entry.path), depth + 1))
            except OSError:
                continue
    return found


def collect_worktrees_and_orphans(
    config: DiskHygieneConfig,
    liveness: LivenessSnapshot,
) -> tuple[list[RepoInventory], list[OrphanWorktreeDir]]:
    """Discover all Git repos, every registered worktree (any size), and unregistered orphan dirs."""
    candidates = _discover_git_dirs(config.repo_roots)
    repos_by_common: dict[Path, Path] = {}
    for cand in candidates:
        common = _git_common_dir(cand)
        if common is None:
            continue
        if common not in repos_by_common:
            repos_by_common[common] = cand

    inventories: list[RepoInventory] = []
    registered_paths: set[Path] = set()
    nested_wt_roots: list[Path] = []

    for common_dir in sorted(repos_by_common):
        seed_dir = repos_by_common[common_dir]
        wt_proc = _run_git(seed_dir, ["worktree", "list", "--porcelain"])
        if wt_proc is None or wt_proc.returncode != 0:
            continue
        raw_entries = _parse_worktree_porcelain(wt_proc.stdout)
        if not raw_entries:
            continue

        main_entry = raw_entries[0]
        main_path = _safe_resolve(main_entry["path"])
        repo_name = main_path.name
        origin_url = _git_origin_url(main_path if main_path.exists() else seed_dir)
        default_ref = _resolve_default_ref(main_path if main_path.exists() else seed_dir, main_entry.get("branch"))

        # Load optional per-project config (fails closed on malformed JSON/schema)
        project_cfg = load_project_config(main_path) if main_path.is_dir() else None

        # Register locked worktrees into liveness snapshot so descendant checks inherit locks
        for entry in raw_entries:
            wt_p = _safe_resolve(entry["path"])
            registered_paths.add(wt_p)
            if entry["locked"]:
                liveness.locked_worktrees.add(wt_p)

        # Also inspect nested agent worktree containers inside main repo if present
        for sub in (".claude/worktrees", ".codex/worktrees"):
            cand_sub = main_path / sub
            if cand_sub.is_dir():
                nested_wt_roots.append(_safe_resolve(cand_sub))

        repo_inv = RepoInventory(
            repo_root=main_path,
            repo_name=repo_name,
            common_dir=common_dir,
            origin_url=origin_url,
            default_ref=default_ref,
            project_config=project_cfg,
        )

        git_anchor = main_path if main_path.exists() else seed_dir
        for idx, entry in enumerate(raw_entries):
            wt_path = _safe_resolve(entry["path"])
            is_main = idx == 0 and not entry["bare"]
            exists = wt_path.exists()
            missing = not exists
            prunable = bool(entry["prunable"]) or missing
            locked = bool(entry["locked"])
            head_sha = entry["head_sha"]

            if missing or entry["bare"]:
                size = SizeReport()
                modified, untracked = 0, 0
                ahead, behind = None, None
                merged = None
                last_commit_at = None
                live_reasons = evaluate_liveness(
                    wt_path,
                    liveness,
                    config,
                    is_locked_worktree=locked,
                    check_recent_activity=False,
                )
                build_dirs: list[BuildDirInfo] = []
            else:
                size = measure_path(wt_path)
                modified, untracked = _git_status_counts(wt_path)
                last_commit_at = _git_last_commit_at(wt_path)
                ahead, behind = _git_ahead_behind(git_anchor, head_sha, default_ref)
                merged = (ahead == 0) if ahead is not None else _git_is_merged(git_anchor, head_sha, default_ref)
                live_reasons = evaluate_liveness(
                    wt_path,
                    liveness,
                    config,
                    latest_mtime=size.latest_mtime,
                    is_locked_worktree=locked,
                    check_recent_activity=True,
                )
                build_dirs = _discover_build_dirs(
                    wt_path,
                    main_path,
                    config,
                    project_cfg,
                    liveness,
                    is_locked=locked,
                )

            repo_inv.worktrees.append(
                WorktreeRecord(
                    repo_root=main_path,
                    repo_name=repo_name,
                    common_dir=common_dir,
                    origin_url=origin_url,
                    path=wt_path,
                    is_main=is_main,
                    head_sha=head_sha,
                    branch=entry["branch"],
                    detached=bool(entry["detached"]),
                    bare=bool(entry["bare"]),
                    missing=missing,
                    prunable=prunable,
                    prunable_reason=entry["prunable_reason"],
                    locked=locked,
                    locked_reason=entry["locked_reason"],
                    merged_into_default=merged,
                    modified=modified,
                    untracked=untracked,
                    ahead=ahead,
                    behind=behind,
                    last_commit_at=last_commit_at,
                    size=size,
                    live_reasons=live_reasons,
                    build_dirs=build_dirs,
                )
            )
        inventories.append(repo_inv)

    # Discover unregistered orphan directories under configured worktree_roots + nested worktree containers
    all_wt_roots: list[Path] = []
    seen_roots: set[Path] = set()
    for r in (*config.worktree_roots, *nested_wt_roots):
        rr = _safe_resolve(r)
        if rr not in seen_roots and rr.is_dir():
            seen_roots.add(rr)
            all_wt_roots.append(rr)

    orphans: list[OrphanWorktreeDir] = []
    seen_orphans: set[Path] = set()
    for wt_root in all_wt_roots:
        try:
            with os.scandir(wt_root) as it:
                children = sorted(
                    (Path(e.path) for e in it if e.is_dir(follow_symlinks=False)),
                    key=lambda p: p.name,
                )
        except OSError:
            continue
        for child in children:
            resolved = _safe_resolve(child)
            if resolved in seen_orphans or resolved in registered_paths:
                continue
            # Do not flag a bucket directory that contains a registered worktree underneath it
            if any(_is_descendant(reg, resolved) for reg in registered_paths):
                continue
            seen_orphans.add(resolved)
            size = measure_path(resolved)
            live_reasons = evaluate_liveness(
                resolved,
                liveness,
                config,
                latest_mtime=size.latest_mtime,
                check_recent_activity=True,
            )
            orphans.append(
                OrphanWorktreeDir(
                    path=resolved,
                    parent_root=wt_root,
                    size=size,
                    live_reasons=live_reasons,
                )
            )

    return inventories, orphans


def _is_descendant(child: Path, ancestor: Path) -> bool:
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False
