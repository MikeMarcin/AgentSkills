"""APFS clone-aware and portable directory sizing using Python stdlib only."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass, field
import os
from pathlib import Path
import stat
import struct
import sys
from typing import Any

# macOS <sys/attr.h> constants verified against Darwin SDK
ATTR_BIT_MAP_COUNT = 5
ATTR_CMN_RETURNED_ATTRS = 0x80000000
ATTR_FILE_ALLOCSIZE = 0x00000004
ATTR_CMNEXT_PRIVATESIZE = 0x00000008
ATTR_CMNEXT_CLONEID = 0x00000100
ATTR_CMNEXT_CLONE_REFCNT = 0x00001000
FSOPT_NOFOLLOW = 0x00000001
FSOPT_ATTR_CMN_EXTENDED = 0x00000020


class _AttrList(ctypes.Structure):
    _fields_ = [
        ("bitmapcount", ctypes.c_uint16),
        ("reserved", ctypes.c_uint16),
        ("commonattr", ctypes.c_uint32),
        ("volattr", ctypes.c_uint32),
        ("dirattr", ctypes.c_uint32),
        ("fileattr", ctypes.c_uint32),
        ("forkattr", ctypes.c_uint32),
    ]


_LIBC: ctypes.CDLL | None = None
if sys.platform == "darwin":
    try:
        _LIBC = ctypes.CDLL("/usr/lib/libSystem.B.dylib", use_errno=True)
        _LIBC.getattrlist.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(_AttrList),
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.c_uint,
        ]
        _LIBC.getattrlist.restype = ctypes.c_int
    except OSError:
        _LIBC = None


@dataclass
class CloneGroup:
    dev: int
    clone_id: int
    refcnt: int
    count: int
    shared_bytes: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "dev": self.dev,
            "clone_id": self.clone_id,
            "refcnt": self.refcnt,
            "count": self.count,
            "shared_bytes": self.shared_bytes,
        }


@dataclass
class SizeReport:
    logical_bytes: int = 0
    private_bytes: int = 0
    shared_clone_bytes: int = 0
    reclaimable_bytes: int = 0
    file_count: int = 0
    sizing_mode: str = "posix-blocks"
    latest_mtime: float = 0.0
    clone_groups: dict[tuple[int, int], CloneGroup] = field(default_factory=dict)

    def to_dict(self, *, include_clone_groups: bool = False) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "logical_bytes": self.logical_bytes,
            "private_bytes": self.private_bytes,
            "shared_clone_bytes": self.shared_clone_bytes,
            "reclaimable_bytes": self.reclaimable_bytes,
            "file_count": self.file_count,
            "sizing_mode": self.sizing_mode,
        }
        if include_clone_groups:
            payload["clone_groups"] = [g.to_dict() for g in self.clone_groups.values()]
        return payload


_APFS_NEEDED_FORK = ATTR_CMNEXT_PRIVATESIZE | ATTR_CMNEXT_CLONEID | ATTR_CMNEXT_CLONE_REFCNT
_APFS_ATTR_LIST = _AttrList(
    bitmapcount=ATTR_BIT_MAP_COUNT,
    reserved=0,
    commonattr=ATTR_CMN_RETURNED_ATTRS,
    volattr=0,
    dirattr=0,
    fileattr=ATTR_FILE_ALLOCSIZE,
    forkattr=_APFS_NEEDED_FORK,
)
_APFS_ATTR_LIST_REF = ctypes.byref(_APFS_ATTR_LIST)
_APFS_RESULT_STRUCT = struct.Struct("<I5IqqQI")
_APFS_FLAGS = FSOPT_NOFOLLOW | FSOPT_ATTR_CMN_EXTENDED


def _query_apfs_file_attrs(
    path_bytes: bytes,
    buf: ctypes.Array[ctypes.c_char] | None = None,
) -> tuple[int, int, int, int] | None:
    """Return (alloc_bytes, private_bytes, clone_id, refcnt) on macOS APFS, or None."""
    if _LIBC is None:
        return None
    if buf is None:
        buf = ctypes.create_string_buffer(128)
    rc = _LIBC.getattrlist(
        path_bytes,
        _APFS_ATTR_LIST_REF,
        buf,
        128,
        _APFS_FLAGS,
    )
    if rc != 0:
        return None
    length, _ret_common, _ret_vol, _ret_dir, ret_file, ret_fork, alloc, priv, clone_id, refcnt = (
        _APFS_RESULT_STRUCT.unpack_from(buf, 0)
    )
    if length < 52 or length > 128:
        return None
    if not (ret_file & ATTR_FILE_ALLOCSIZE) or (ret_fork & _APFS_NEEDED_FORK) != _APFS_NEEDED_FORK:
        return None
    if alloc < 0 or priv < 0:
        return None
    return alloc, priv, clone_id, refcnt


def _fallback_file_bytes(st: os.stat_result) -> tuple[int, str]:
    blocks = getattr(st, "st_blocks", None)
    if blocks is not None and blocks >= 0:
        return int(blocks) * 512, "posix-blocks"
    return int(st.st_size), "logical-fallback"


def _iter_regular_files(root: Path):
    """Yield (path_str, lstat_result) for regular files under root without following symlinks."""
    root_str = str(root)
    try:
        root_st = os.lstat(root_str)
    except OSError:
        return
    if stat.S_ISREG(root_st.st_mode):
        yield root_str, root_st
        return
    if not stat.S_ISDIR(root_st.st_mode):
        return

    stack: list[str] = [root_str]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as it:
                for entry in it:
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    mode = st.st_mode
                    if stat.S_ISREG(mode):
                        yield entry.path, st
                    elif stat.S_ISDIR(mode):
                        stack.append(entry.path)
        except OSError:
            continue


def measure_path(target: Path, *, allow_apfs: bool = True) -> SizeReport:
    """Measure logical, private, shared clone, and reclaimable bytes for a file or directory."""
    report = SizeReport()
    try:
        top_st = os.lstat(target)
        report.latest_mtime = float(top_st.st_mtime)
    except OSError:
        return report

    seen_inodes: set[tuple[int, int]] = set()
    used_apfs = False
    used_blocks = False
    used_logical = False
    apfs_enabled = allow_apfs and _LIBC is not None
    apfs_buf = ctypes.create_string_buffer(128) if apfs_enabled else None
    clone_groups = report.clone_groups
    logical_bytes = 0
    private_bytes = 0
    latest_mtime = report.latest_mtime
    file_count = 0

    for file_path_str, st in _iter_regular_files(target):
        if st.st_mtime > latest_mtime:
            latest_mtime = float(st.st_mtime)
        file_count += 1
        if st.st_nlink > 1:
            inode_key = (st.st_dev, st.st_ino)
            if inode_key in seen_inodes:
                continue
            seen_inodes.add(inode_key)

        apfs_attrs = _query_apfs_file_attrs(os.fsencode(file_path_str), apfs_buf) if apfs_enabled else None
        if apfs_attrs is not None:
            alloc, priv, clone_id, refcnt = apfs_attrs
            used_apfs = True
            logical_bytes += alloc
            private_bytes += priv
            if refcnt > 1 and alloc > priv and clone_id != 0:
                shared = alloc - priv
                dev = st.st_dev
                group_key = (dev, clone_id)
                existing = clone_groups.get(group_key)
                if existing is None:
                    clone_groups[group_key] = CloneGroup(
                        dev=dev,
                        clone_id=clone_id,
                        refcnt=refcnt,
                        count=1,
                        shared_bytes=shared,
                    )
                else:
                    existing.count += 1
                    if shared > existing.shared_bytes:
                        existing.shared_bytes = shared
                    if refcnt > existing.refcnt:
                        existing.refcnt = refcnt
        else:
            size_bytes, mode = _fallback_file_bytes(st)
            if mode == "posix-blocks":
                used_blocks = True
            else:
                used_logical = True
            logical_bytes += size_bytes
            private_bytes += size_bytes

    report.latest_mtime = latest_mtime
    report.file_count = file_count
    report.logical_bytes = logical_bytes
    report.private_bytes = private_bytes

    reclaimable = private_bytes
    shared_outside = 0
    for group in clone_groups.values():
        if group.count >= group.refcnt:
            reclaimable += group.shared_bytes
        else:
            shared_outside += group.shared_bytes

    report.reclaimable_bytes = reclaimable
    report.shared_clone_bytes = shared_outside
    if used_apfs:
        report.sizing_mode = "apfs-clone-aware"
    elif used_blocks:
        report.sizing_mode = "posix-blocks"
    elif used_logical:
        report.sizing_mode = "logical-fallback"
    else:
        report.sizing_mode = "apfs-clone-aware" if apfs_enabled else "posix-blocks"
    return report


def combine_size_reports(reports: list[SizeReport]) -> dict[str, int]:
    """Compute combined set-level logical, private, shared and reclaimable bytes across targets."""
    logical = sum(r.logical_bytes for r in reports)
    private = sum(r.private_bytes for r in reports)
    merged: dict[tuple[int, int], CloneGroup] = {}
    for report in reports:
        for key, group in report.clone_groups.items():
            existing = merged.get(key)
            if existing is None:
                merged[key] = CloneGroup(
                    dev=group.dev,
                    clone_id=group.clone_id,
                    refcnt=group.refcnt,
                    count=group.count,
                    shared_bytes=group.shared_bytes,
                )
            else:
                existing.count += group.count
                existing.shared_bytes = max(existing.shared_bytes, group.shared_bytes)
                existing.refcnt = max(existing.refcnt, group.refcnt)

    reclaimable = private
    shared_outside = 0
    for group in merged.values():
        if group.count >= group.refcnt:
            reclaimable += group.shared_bytes
        else:
            shared_outside += group.shared_bytes
    return {
        "logical_bytes": logical,
        "private_bytes": private,
        "shared_clone_bytes": shared_outside,
        "reclaimable_bytes": reclaimable,
    }
