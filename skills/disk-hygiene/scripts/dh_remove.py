"""Permanent removal of an already verified path, shared by prune and cold archive."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import sys
from typing import Any


def remove_tree_no_follow(target: Path) -> None:
    """Delete a directory tree, including read-only parts, without following or changing link targets."""
    resolved_target = target.resolve()

    def _handle_readonly(func: Any, path_str: str, _exc: Any) -> None:
        path = Path(path_str)
        # Resolve only the parent. The entry may be a link leading out of the tree, and unlinking
        # it is still a change inside the tree.
        if not (path.parent.resolve() / path.name).is_relative_to(resolved_target):
            raise  # the error rmtree is handling
        for candidate in (path.parent, path):
            try:
                mode = os.lstat(candidate).st_mode
                if not stat.S_ISLNK(mode):  # chmod would follow it
                    os.chmod(candidate, mode | stat.S_IWUSR | stat.S_IXUSR)
            except OSError:
                pass
        func(path_str)

    if sys.version_info >= (3, 12):
        shutil.rmtree(target, onexc=_handle_readonly)
    else:
        shutil.rmtree(target, onerror=_handle_readonly)
