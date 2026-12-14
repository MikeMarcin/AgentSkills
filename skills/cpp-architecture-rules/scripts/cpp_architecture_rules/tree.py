"""Source trees the engine reads: a directory on disk or files held in memory.

A tree lists files only below its declared scan roots, never from the
repository root, so build trees and nested worktrees elsewhere in a checkout
are never walked. Named files outside the scan roots may still be read one at
a time. Paths are POSIX-style and relative to the tree's root on every
platform.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path, PurePosixPath

from . import lexer

# The views every source file offers. A rule set may add its own.
RAW = "raw"
COMPACT = "compact"
CODE = "code"
CODE_COMPACT = "code_compact"
BARE = "bare"
BARE_COMPACT = "bare_compact"
STANDARD_VIEWS = (RAW, COMPACT, CODE, CODE_COMPACT, BARE, BARE_COMPACT)


def normalize_scan_root(root: str) -> str:
    """A scan root is a nonempty relative POSIX directory such as ``src``."""
    cleaned = root.strip("/")
    path = PurePosixPath(cleaned)
    if (
        not cleaned
        or path.is_absolute()
        or "\\" in root
        or any(part in ("", ".", "..") or any(c in part for c in "*?[]") for part in path.parts)
    ):
        raise ValueError(f"scan root must be a relative directory without wildcards: {root!r}")
    return str(path)


def is_glob(pattern: str) -> bool:
    return any(character in pattern for character in "*?[")


class SourceFile:
    """One file, read once. Text views are derived lazily and cached.

    Text views decode UTF-8 with ``surrogateescape`` so invalid bytes survive
    as unmatched surrogates instead of raising, and read CRLF as LF on every
    platform. ``data`` keeps the exact bytes for hash rules.
    """

    __slots__ = ("path", "data", "_text", "_segments", "_views", "_view_builders", "_sha256", "_cmake_commands")

    def __init__(self, path: str, data: bytes, view_builders: Mapping[str, Callable[["SourceFile"], str]]):
        self.path = path
        self.data = data
        self._text: str | None = None
        self._segments: tuple[lexer.Segment, ...] | None = None
        self._views: dict[str, str] = {}
        self._view_builders = view_builders
        self._sha256: str | None = None
        self._cmake_commands: tuple[object, ...] | None = None

    @property
    def text(self) -> str:
        if self._text is None:
            self._text = self.data.decode("utf-8", errors="surrogateescape").replace("\r\n", "\n")
        return self._text

    @property
    def segments(self) -> tuple[lexer.Segment, ...]:
        if self._segments is None:
            self._segments = lexer.lex(self.text)
        return self._segments

    @property
    def sha256(self) -> str:
        if self._sha256 is None:
            self._sha256 = hashlib.sha256(self.data).hexdigest()
        return self._sha256

    def view(self, name: str) -> str:
        cached = self._views.get(name)
        if cached is not None:
            return cached
        if name == RAW:
            value = self.text
        elif name == COMPACT:
            value = lexer.compact(self.text)
        elif name == CODE:
            value = lexer.strip(self.text, self.segments, literals=False)
        elif name == CODE_COMPACT:
            value = lexer.compact(self.view(CODE))
        elif name == BARE:
            value = lexer.strip(self.text, self.segments, literals=True)
        elif name == BARE_COMPACT:
            value = lexer.compact(self.view(BARE))
        else:
            builder = self._view_builders.get(name)
            if builder is None:
                raise KeyError(f"unknown view {name!r}")
            value = builder(self)
        self._views[name] = value
        return value


class Tree:
    """Interface: list files below scan roots, test and read single files."""

    def __init__(self, scan_roots: Iterable[str]):
        self.scan_roots = tuple(normalize_scan_root(root) for root in scan_roots)
        if not self.scan_roots:
            raise ValueError("a tree needs at least one scan root")

    def listing(self) -> tuple[str, ...]:
        """Every regular file below the scan roots, sorted."""
        raise NotImplementedError

    def exists(self, path: str) -> bool:
        raise NotImplementedError

    def read(self, path: str) -> bytes:
        """The file's bytes; raises OSError when it cannot be read."""
        raise NotImplementedError

    def describe(self) -> str:
        raise NotImplementedError


class DiskTree(Tree):
    """A directory on disk. Links are not followed into directories, and a
    link to a file is not listed: only regular files are scanned."""

    def __init__(self, root: Path | str, scan_roots: Iterable[str]):
        super().__init__(scan_roots)
        self.root = Path(root)
        self._listing: tuple[str, ...] | None = None

    def listing(self) -> tuple[str, ...]:
        if self._listing is None:
            found: list[str] = []
            for scan_root in self.scan_roots:
                base = self.root / scan_root
                if not base.is_dir() or base.is_symlink():
                    continue
                stack: list[tuple[Path, str]] = [(base, scan_root)]
                while stack:
                    directory, rel_dir = stack.pop()
                    subdirs: list[tuple[Path, str]] = []
                    try:
                        with os.scandir(directory) as entries:
                            for entry in entries:
                                try:
                                    if entry.is_symlink():
                                        continue
                                    if entry.is_file(follow_symlinks=False):
                                        found.append(f"{rel_dir}/{entry.name}")
                                    elif entry.is_dir(follow_symlinks=False):
                                        subdirs.append((Path(entry.path), f"{rel_dir}/{entry.name}"))
                                except OSError:
                                    continue
                    except OSError:
                        continue
                    stack.extend(subdirs)
            self._listing = tuple(sorted(set(found)))
        return self._listing

    def _full(self, path: str) -> Path:
        relative = PurePosixPath(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"path escapes the tree: {path!r}")
        return self.root.joinpath(*relative.parts)

    def exists(self, path: str) -> bool:
        full = self._full(path)
        if full.is_symlink() or not full.is_file():
            return False
        current = self.root
        for part in PurePosixPath(path).parts[:-1]:
            current = current / part
            if current.is_symlink():
                return False
        return True

    def read(self, path: str) -> bytes:
        return self._full(path).read_bytes()

    def describe(self) -> str:
        return str(self.root)


class MemoryTree(Tree):
    """Files held in memory, for tests and in-process contract runs.

    A value may be ``bytes``, ``str`` (encoded as UTF-8 without newline
    translation) or an ``OSError`` instance, which ``read`` raises: that is
    how a test makes a file unreadable.
    """

    def __init__(self, files: Mapping[str, bytes | str | OSError], scan_roots: Iterable[str]):
        super().__init__(scan_roots)
        self.files: dict[str, bytes | OSError] = {}
        for path, value in files.items():
            normalized = PurePosixPath(path).as_posix()
            self.files[normalized] = value.encode("utf-8") if isinstance(value, str) else value

    def listing(self) -> tuple[str, ...]:
        prefixes = tuple(root + "/" for root in self.scan_roots)
        return tuple(sorted(path for path in self.files if path.startswith(prefixes)))

    def exists(self, path: str) -> bool:
        return path in self.files

    def read(self, path: str) -> bytes:
        value = self.files.get(path)
        if value is None:
            raise FileNotFoundError(path)
        if isinstance(value, OSError):
            raise value
        return value

    def describe(self) -> str:
        return "<memory>"
