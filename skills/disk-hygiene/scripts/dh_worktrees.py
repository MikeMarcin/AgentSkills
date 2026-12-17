"""Size-independent Git worktree inventory and unregistered orphan directory discovery."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import fnmatch
import os
from pathlib import Path
import subprocess
from typing import Any

from dh_apfs import SizeIndex, SizeReport
from dh_config import DiskHygieneConfig, ProjectConfig, load_project_config
from dh_liveness import LivenessSnapshot, Protection, explain_liveness
from dh_orphans import (
    EVIDENCE_EMPTY_STUB,
    NOTE_NO_EVIDENCE,
    Inspection,
    inspect_unregistered_dir,
)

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
NESTED_WORKTREE_CONTAINERS = (".claude/worktrees", ".codex/worktrees")
GIT_WORKERS = 8


@dataclass(frozen=True)
class Scope:
    """Targets to refresh: exact paths, or everything at or below `under`."""

    exact: frozenset[Path] = frozenset()
    under: tuple[Path, ...] = ()
    # Plans only need to know a target is still live, not how big it is.
    skip_live_sizing: bool = False

    def covers(self, path: Path) -> bool:
        return path in self.exact or any(path == u or _is_descendant(path, u) for u in self.under)

    def touches(self, path: Path) -> bool:
        """Return True if path, or something inside it, is in scope."""
        return self.covers(path) or any(_is_descendant(p, path) for p in (*self.exact, *self.under))


def in_scope(scope: Scope | None, path: Path) -> bool:
    return scope is None or scope.covers(path)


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
    protected_by: list[dict[str, Any]] = field(default_factory=list)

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
            "protected_by": list(self.protected_by),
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
    protected_by: list[dict[str, Any]] = field(default_factory=list)
    status_known: bool = True
    in_scope: bool = True

    @property
    def merged_clean(self) -> bool:
        return self.merged_into_default is True and self.status_known and self.modified == 0 and self.untracked == 0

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
            "status_known": self.status_known,
            "ahead": self.ahead,
            "behind": self.behind,
            "last_commit_at": self.last_commit_at,
            "live_protected": self.live_protected,
            "live_reasons": list(self.live_reasons),
            "protected_by": list(self.protected_by),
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
    evidence: str = ""
    gitdir: str | None = None
    protected_by: list[dict[str, Any]] = field(default_factory=list)

    @property
    def live_protected(self) -> bool:
        return bool(self.live_reasons)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "parent_root": str(self.parent_root),
            "evidence": self.evidence,
            "gitdir": self.gitdir,
            "live_protected": self.live_protected,
            "live_reasons": list(self.live_reasons),
            "protected_by": list(self.protected_by),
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


def _git_status_counts(wt_path: Path) -> tuple[int, int] | None:
    """Return (modified, untracked), or None when Git could not answer; never read that as clean."""
    proc = _run_git(wt_path, ["status", "--porcelain", "--untracked-files=normal"], timeout=120.0)
    if proc is None or proc.returncode != 0:
        return None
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


def _find_build_dirs(
    wt_path: Path,
    config: DiskHygieneConfig,
    project_cfg: ProjectConfig | None,
) -> list[tuple[Path, str, bool]]:
    """Return (resolved path, relative path, is ignored) for each regenerable build directory."""
    if not wt_path.is_dir():
        return []
    patterns = list(config.build_dir_patterns)
    declared_project: set[str] = set()
    if project_cfg is not None:
        for pat in project_cfg.build_dirs:
            declared_project.add(pat)
            if pat not in patterns:
                patterns.append(pat)

    found: list[tuple[Path, str, bool]] = []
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
        found.append((resolved, rel_path, ignored))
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


@dataclass
class _RepoListing:
    """Everything `git` reports about one repository before any worktree is inspected."""

    common_dir: Path
    main_path: Path
    git_anchor: Path
    origin_url: str | None
    default_ref: str | None
    project_config: ProjectConfig | None
    entries: list[dict[str, Any]]


@dataclass
class _WorktreeGitFacts:
    """Per-worktree Git answers, gathered in parallel."""

    status: tuple[int, int] | None = None
    last_commit_at: str | None = None
    ahead: int | None = None
    behind: int | None = None
    merged: bool | None = None
    build_dirs: list[tuple[Path, str, bool]] = field(default_factory=list)


def _list_repo(common_dir: Path, seed_dir: Path) -> _RepoListing | None:
    wt_proc = _run_git(seed_dir, ["worktree", "list", "--porcelain"])
    if wt_proc is None or wt_proc.returncode != 0:
        return None
    entries = _parse_worktree_porcelain(wt_proc.stdout)
    if not entries:
        return None
    for entry in entries:
        entry["resolved_path"] = _safe_resolve(entry["path"])
    main_path = entries[0]["resolved_path"]
    git_anchor = main_path if main_path.exists() else seed_dir
    return _RepoListing(
        common_dir=common_dir,
        main_path=main_path,
        git_anchor=git_anchor,
        origin_url=_git_origin_url(git_anchor),
        default_ref=_resolve_default_ref(git_anchor, entries[0].get("branch")),
        # Fails closed on malformed JSON/schema
        project_config=load_project_config(main_path) if main_path.is_dir() else None,
        entries=entries,
    )


def _gather_git_facts(
    listing: _RepoListing, entry: dict[str, Any], config: DiskHygieneConfig
) -> _WorktreeGitFacts:
    wt_path = entry["resolved_path"]
    head_sha = entry["head_sha"]
    ahead, behind = _git_ahead_behind(listing.git_anchor, head_sha, listing.default_ref)
    if ahead is not None:
        merged: bool | None = ahead == 0
    else:
        merged = _git_is_merged(listing.git_anchor, head_sha, listing.default_ref)
    return _WorktreeGitFacts(
        status=_git_status_counts(wt_path),
        last_commit_at=_git_last_commit_at(wt_path),
        ahead=ahead,
        behind=behind,
        merged=merged,
        build_dirs=_find_build_dirs(wt_path, config, listing.project_config),
    )


def _size_and_protect(
    path: Path,
    sizer: SizeIndex,
    liveness: LivenessSnapshot,
    config: DiskHygieneConfig,
    scope: Scope | None,
    *,
    is_locked: bool = False,
) -> tuple[SizeReport, Protection]:
    if scope is not None and scope.skip_live_sizing:
        early = explain_liveness(
            path, liveness, config, is_locked_worktree=is_locked, check_recent_activity=False
        )
        if early.reasons:
            return SizeReport(), early
    size = sizer.measure(path)
    protection = explain_liveness(
        path,
        liveness,
        config,
        latest_mtime=size.latest_mtime,
        is_locked_worktree=is_locked,
        check_recent_activity=True,
    )
    return size, protection


def _build_worktree_record(
    listing: _RepoListing,
    entry: dict[str, Any],
    facts: _WorktreeGitFacts | None,
    *,
    config: DiskHygieneConfig,
    liveness: LivenessSnapshot,
    sizer: SizeIndex,
    scope: Scope | None,
) -> WorktreeRecord:
    wt_path = entry["resolved_path"]
    locked = bool(entry["locked"])
    missing = not wt_path.exists()
    covered = in_scope(scope, wt_path)
    record = WorktreeRecord(
        repo_root=listing.main_path,
        repo_name=listing.main_path.name,
        common_dir=listing.common_dir,
        origin_url=listing.origin_url,
        path=wt_path,
        is_main=entry is listing.entries[0] and not entry["bare"],
        head_sha=entry["head_sha"],
        branch=entry["branch"],
        detached=bool(entry["detached"]),
        bare=bool(entry["bare"]),
        missing=missing,
        prunable=bool(entry["prunable"]) or missing,
        prunable_reason=entry["prunable_reason"],
        locked=locked,
        locked_reason=entry["locked_reason"],
        merged_into_default=None,
        modified=0,
        untracked=0,
        ahead=None,
        behind=None,
        last_commit_at=None,
        size=SizeReport(),
        in_scope=covered,
    )
    if facts is None:
        protection = explain_liveness(
            wt_path, liveness, config, is_locked_worktree=locked, check_recent_activity=False
        )
        record.live_reasons, record.protected_by = protection.reasons, protection.sources
        return record

    record.status_known = facts.status is not None
    record.modified, record.untracked = facts.status or (0, 0)
    record.last_commit_at = facts.last_commit_at
    record.ahead, record.behind = facts.ahead, facts.behind
    record.merged_into_default = facts.merged
    if covered:
        record.size, protection = _size_and_protect(
            wt_path, sizer, liveness, config, scope, is_locked=locked
        )
        record.live_reasons, record.protected_by = protection.reasons, protection.sources
    for path, rel_path, ignored in facts.build_dirs:
        if not in_scope(scope, path):
            continue
        size, protection = _size_and_protect(path, sizer, liveness, config, scope, is_locked=locked)
        record.build_dirs.append(
            BuildDirInfo(
                path=path,
                rel_path=rel_path,
                worktree_path=wt_path,
                repo_root=listing.main_path,
                size=size,
                latest_mtime=size.latest_mtime,
                live_reasons=protection.reasons,
                is_ignored=ignored,
                protected_by=protection.sources,
            )
        )
    return record


def _child_dirs(path: Path) -> list[Path]:
    try:
        with os.scandir(path) as it:
            return sorted((Path(e.path) for e in it if e.is_dir(follow_symlinks=False)), key=lambda p: p.name)
    except OSError:
        return []


def find_unregistered_dirs(
    worktree_roots: list[Path], registered: set[Path]
) -> tuple[list[tuple[Path, Path, Inspection]], list[tuple[Path, Path, Inspection]]]:
    """Split unregistered directories into proven orphans and ones left alone, as (path, root, why).

    Looks at each root's children and, because tools nest worktrees as `<root>/<id>/<repo>`, at
    the children of plain containers. An empty grandchild counts only beside a real worktree.
    """
    orphans: list[tuple[Path, Path, Inspection]] = []
    unverified: list[tuple[Path, Path, Inspection]] = []
    roots = set(worktree_roots)
    holders = {parent for path in (*registered, *roots) for parent in path.parents}
    seen: set[Path] = set()

    def inspect(path: Path) -> Inspection | None:
        if path in registered or path in roots or path in seen:
            return None
        return inspect_unregistered_dir(path)

    for root in worktree_roots:
        for child in map(_safe_resolve, _child_dirs(root)):
            found = inspect(child)
            if found is None:
                continue
            seen.add(child)
            if found.evidence and child not in holders:
                orphans.append((child, root, found))
                continue
            nested: list[tuple[Path, Path, Inspection]] = []
            if found.note == NOTE_NO_EVIDENCE:
                for grandchild in map(_safe_resolve, _child_dirs(child)):
                    inner = inspect(grandchild)
                    if inner is not None and grandchild not in holders:
                        nested.append((grandchild, root, inner))
            is_bucket = any(path.parent == child for path in registered) or any(
                inner.evidence and inner.evidence != EVIDENCE_EMPTY_STUB for _, _, inner in nested
            )
            if not is_bucket:
                if child not in holders:
                    unverified.append((child, root, found))
                continue
            for row in nested:
                seen.add(row[0])
                (orphans if row[2].evidence else unverified).append(row)
    return orphans, unverified


def collect_worktrees_and_orphans(
    config: DiskHygieneConfig,
    liveness: LivenessSnapshot,
    sizer: SizeIndex | None = None,
    scope: Scope | None = None,
) -> tuple[list[RepoInventory], list[OrphanWorktreeDir], list[dict[str, Any]]]:
    """Discover Git repos, every registered worktree (any size), proven orphans and unverified dirs."""
    sizer = sizer or SizeIndex()
    with ThreadPoolExecutor(max_workers=GIT_WORKERS) as pool:
        candidates = _discover_git_dirs(config.repo_roots)
        repos_by_common: dict[Path, Path] = {}
        for cand, common in zip(candidates, pool.map(_git_common_dir, candidates)):
            if common is not None:
                repos_by_common.setdefault(common, cand)
        commons = sorted(repos_by_common)
        listings = [
            found for found in pool.map(_list_repo, commons, [repos_by_common[c] for c in commons]) if found
        ]

        # Every checkout and lock must be known before any target's liveness is judged.
        registered_paths: set[Path] = set()
        worktree_roots = [_safe_resolve(r) for r in config.worktree_roots]
        for listing in listings:
            for idx, entry in enumerate(listing.entries):
                wt_path = entry["resolved_path"]
                registered_paths.add(wt_path)
                liveness.register_checkout(wt_path, listing.common_dir, linked=idx > 0)
                if entry["locked"]:
                    liveness.locked_worktrees.add(wt_path)
            worktree_roots.extend(_safe_resolve(listing.main_path / sub) for sub in NESTED_WORKTREE_CONTAINERS)

        def facts_for(job: tuple[_RepoListing, dict[str, Any]]) -> _WorktreeGitFacts | None:
            listing, entry = job
            wt_path = entry["resolved_path"]
            if entry["bare"] or not wt_path.exists() or not (scope is None or scope.touches(wt_path)):
                return None
            return _gather_git_facts(listing, entry, config)

        jobs = [(listing, entry) for listing in listings for entry in listing.entries]
        all_facts = list(pool.map(facts_for, jobs))

    inventories: list[RepoInventory] = []
    facts_iter = iter(all_facts)
    for listing in listings:
        inventories.append(
            RepoInventory(
                repo_root=listing.main_path,
                repo_name=listing.main_path.name,
                common_dir=listing.common_dir,
                origin_url=listing.origin_url,
                default_ref=listing.default_ref,
                project_config=listing.project_config,
                worktrees=[
                    _build_worktree_record(
                        listing,
                        entry,
                        next(facts_iter),
                        config=config,
                        liveness=liveness,
                        sizer=sizer,
                        scope=scope,
                    )
                    for entry in listing.entries
                ],
            )
        )

    roots = [root for root in dict.fromkeys(worktree_roots) if root.is_dir()]
    proven, unverified = find_unregistered_dirs(roots, registered_paths)
    orphans: list[OrphanWorktreeDir] = []
    for path, parent_root, found in proven:
        if not in_scope(scope, path):
            continue
        size, protection = _size_and_protect(path, sizer, liveness, config, scope)
        orphans.append(
            OrphanWorktreeDir(
                path=path,
                parent_root=parent_root,
                size=size,
                live_reasons=protection.reasons,
                evidence=found.evidence or "",
                gitdir=found.gitdir,
                protected_by=protection.sources,
            )
        )
    unverified_rows = [
        {"path": str(path), "parent_root": str(root), "reason": found.note, "gitdir": found.gitdir}
        for path, root, found in unverified
    ]
    return inventories, orphans, unverified_rows


def _is_descendant(child: Path, ancestor: Path) -> bool:
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False
