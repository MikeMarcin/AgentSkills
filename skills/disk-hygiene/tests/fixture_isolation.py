"""Keep fixture runs away from the developer's real state.

Config fields default to paths under $HOME (salvage bundles, snapshots, archive index). A fixture
config that omits one would inventory, and could plan and apply against, the real directory.
"""
from __future__ import annotations

import atexit
import os
from pathlib import Path
import shutil
import tempfile
from typing import Any

ISOLATED_HOME = Path(tempfile.mkdtemp(prefix="disk-hygiene-home-"))
atexit.register(shutil.rmtree, ISOLATED_HOME, ignore_errors=True)


def isolated_env() -> dict[str, str]:
    env = dict(os.environ)
    env["HOME"] = str(ISOLATED_HOME)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("DISK_HYGIENE_CONFIG", None)
    return env


def isolate_config(data: dict[str, Any], config_path: Path) -> dict[str, Any]:
    """Fill omitted state paths with fixture paths (also covers in-process load_config calls)."""
    state = config_path.parent / "isolated-state"
    defaults = {
        "salvage_root": str(state / "salvage"),
        "snapshot_dir": str(state / "snapshots"),
        "archive_index_path": str(state / "archive-index.jsonl"),
    }
    return {**defaults, **data}


def make_stale_worktree(path: Path, repo: Path, name: str | None = None) -> Path:
    """Leave what `git worktree prune` leaves: a .git file naming an admin dir that is gone."""
    path.mkdir(parents=True, exist_ok=True)
    (path / ".git").write_text(f"gitdir: {repo.resolve()}/.git/worktrees/{name or path.name}\n", encoding="utf-8")
    return path
