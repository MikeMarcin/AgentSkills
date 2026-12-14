#!/usr/bin/env python3
"""Locate the CLI once; callers retain its absolute path for the session."""
from pathlib import Path
import os
import shutil
import sys


def _resolve_executable(path: Path) -> Path | None:
    try:
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve(strict=True)
    except OSError:
        return None
    return None


def locate() -> Path | None:
    candidate = shutil.which("bpr")
    if candidate is not None:
        resolved = _resolve_executable(Path(candidate))
        if resolved is not None:
            return resolved
    fallbacks = []
    if sys.platform == "darwin":
        fallbacks.extend([
            Path("/Applications/BetterPullReview.app/Contents/MacOS/bpr"),
            Path.home() / "Applications/BetterPullReview.app/Contents/MacOS/bpr",
        ])
    dev_name = "bpr.exe" if sys.platform == "win32" else "bpr"
    fallbacks.append(Path.home() / ".local/opt/bpr-tour-cli/bin" / dev_name)
    for path in fallbacks:
        resolved = _resolve_executable(path)
        if resolved is not None:
            return resolved
    return None


def main() -> int:
    candidate = locate()
    if candidate is None:
        if sys.platform == "darwin":
            hint = ('Install a macOS BetterPullReview app with local automation in /Applications '
                    '(or ~/Applications), or provide the absolute path to its Contents/MacOS/bpr. '
                    'For a terminal: export PATH="/Applications/BetterPullReview.app/Contents/MacOS:$PATH".')
        else:
            hint = ('Put the bpr executable on PATH, build the developer fallback in '
                    '~/.local/opt/bpr-tour-cli/bin, or provide its absolute path.')
        print(f'bpr was not found. {hint} See references/setup.md for setup details.', file=sys.stderr)
        return 1
    print(candidate)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
