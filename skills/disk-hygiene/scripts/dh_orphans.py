"""Positive evidence that an unregistered directory is a stale Git worktree or an empty stub.

Being unregistered under a worktree root proves nothing: the directory may be a standalone
repository, a notes folder or a worktree of a repository outside the configured roots.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import stat

EVIDENCE_MISSING_ADMIN = "stale-worktree-missing-admin-dir"
EVIDENCE_INVALID_ADMIN = "stale-worktree-invalid-admin-dir"
EVIDENCE_EMPTY_STUB = "empty-worktree-stub"

NOTE_STANDALONE = "standalone-repository"
NOTE_REGISTERED = "registered-to-another-repository"
NOTE_MOVED = "moved-or-copied-worktree"
NOTE_UNPROVABLE = "gitdir-unreachable"
NOTE_NOT_WORKTREE = "git-file-is-not-a-worktree"
NOTE_NO_EVIDENCE = "no-worktree-evidence"

# Finder metadata does not make an empty directory non-empty.
_IGNORED_STUB_FILES = {".DS_Store"}
_MAX_STUB_DIRS = 1000
# A gitdir below these can vanish with an unmounted volume instead of a pruned worktree.
_MOUNT_PARENTS = ("/Volumes", "/mnt", "/media", "/net", "/run/media")


@dataclass(frozen=True)
class Inspection:
    """`evidence` is set only for a proven orphan; `note` says why anything else was left alone."""

    evidence: str | None = None
    note: str | None = None
    gitdir: str | None = None


def _is_empty_tree(path: Path) -> bool:
    stack = [str(path)]
    visited = 0
    while stack:
        visited += 1
        if visited > _MAX_STUB_DIRS:
            return False
        try:
            with os.scandir(stack.pop()) as it:
                for entry in it:
                    if entry.is_dir(follow_symlinks=False):
                        stack.append(entry.path)
                    elif entry.name not in _IGNORED_STUB_FILES:
                        return False
        except OSError:
            return False
    return True


def _read_gitdir(marker: Path) -> Path | None:
    try:
        with marker.open("r", encoding="utf-8") as fh:
            text = fh.read(8192)
    except (OSError, UnicodeDecodeError):
        return None
    first = text.splitlines()[0] if text else ""
    raw = first.removeprefix("gitdir:").strip()
    if not first.startswith("gitdir:") or not raw:
        return None
    return Path(os.path.normpath(marker.parent / raw))


def _exists(path: Path) -> bool | None:
    """Return None when existence cannot be decided (permissions, I/O error)."""
    try:
        os.lstat(path)
        return True
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return None


def _inspect_git_file(path: Path) -> Inspection:
    admin = _read_gitdir(path / ".git")
    # Submodules and --separate-git-dir also use .git files, but never <common>/worktrees/<name>.
    if admin is None or admin.parent.name != "worktrees":
        return Inspection(note=NOTE_NOT_WORKTREE, gitdir=str(admin) if admin else None)
    gitdir = str(admin)
    admin_exists = _exists(admin)
    if admin_exists is None:
        return Inspection(note=NOTE_UNPROVABLE, gitdir=gitdir)
    if not admin_exists:
        on_mount = any(gitdir.startswith(parent + "/") for parent in _MOUNT_PARENTS)
        if on_mount and not _exists(admin.parent.parent):
            return Inspection(note=NOTE_UNPROVABLE, gitdir=gitdir)
        return Inspection(evidence=EVIDENCE_MISSING_ADMIN, gitdir=gitdir)
    has_head, has_backlink = _exists(admin / "HEAD"), _exists(admin / "gitdir")
    if has_head is False and has_backlink is False:
        return Inspection(evidence=EVIDENCE_INVALID_ADMIN, gitdir=gitdir)
    try:
        raw_back = (admin / "gitdir").read_text(encoding="utf-8").strip()
        points_here = raw_back and os.path.samefile(os.path.normpath(admin / raw_back), path / ".git")
    except (OSError, UnicodeDecodeError):
        points_here = False
    return Inspection(note=NOTE_REGISTERED if points_here else NOTE_MOVED, gitdir=gitdir)


def inspect_unregistered_dir(path: Path) -> Inspection:
    """Classify a directory that no watched repository lists as a worktree."""
    try:
        if not stat.S_ISDIR(os.lstat(path).st_mode):
            return Inspection(note=NOTE_NO_EVIDENCE)
    except OSError:
        return Inspection(note=NOTE_NO_EVIDENCE)
    try:
        marker_mode = os.lstat(path / ".git").st_mode
    except FileNotFoundError:
        if _is_empty_tree(path):
            return Inspection(evidence=EVIDENCE_EMPTY_STUB)
        return Inspection(note=NOTE_NO_EVIDENCE)
    except OSError:
        return Inspection(note=NOTE_UNPROVABLE)
    if stat.S_ISREG(marker_mode):
        return _inspect_git_file(path)
    return Inspection(note=NOTE_STANDALONE)

