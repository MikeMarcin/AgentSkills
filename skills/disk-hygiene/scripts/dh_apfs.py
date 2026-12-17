"""APFS clone-aware and portable directory sizing using Python stdlib only.

`SizeIndex` walks every directory at most once, in parallel, and answers any number of
overlapping `measure()` calls (repo, nested worktree, build dir, watched root) from that walk.
"""
from __future__ import annotations

import ctypes
from dataclasses import dataclass, field
import os
from pathlib import Path
import plistlib
import stat
import struct
import subprocess
import sys
import threading
from typing import Any, Iterable, NamedTuple

# macOS <sys/attr.h> constants verified against Darwin SDK
ATTR_BIT_MAP_COUNT = 5
ATTR_CMN_NAME = 0x00000001
ATTR_CMN_DEVID = 0x00000002
ATTR_CMN_OBJTYPE = 0x00000008
ATTR_CMN_MODTIME = 0x00000400
ATTR_CMN_FILEID = 0x02000000
ATTR_CMN_ERROR = 0x20000000
ATTR_CMN_RETURNED_ATTRS = 0x80000000
ATTR_FILE_LINKCOUNT = 0x00000001
ATTR_FILE_ALLOCSIZE = 0x00000004
ATTR_CMNEXT_PRIVATESIZE = 0x00000008
ATTR_CMNEXT_CLONEID = 0x00000100
ATTR_CMNEXT_EXT_FLAGS = 0x00000200
ATTR_CMNEXT_CLONE_REFCNT = 0x00001000
EF_MAY_SHARE_BLOCKS = 0x00000001
FSOPT_NOFOLLOW = 0x00000001
FSOPT_PACK_INVAL_ATTRS = 0x00000008
FSOPT_ATTR_CMN_EXTENDED = 0x00000020
VREG = 1
VDIR = 2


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
        _LIBC.getattrlistbulk.argtypes = [
            ctypes.c_int,
            ctypes.POINTER(_AttrList),
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.c_uint64,
        ]
        _LIBC.getattrlistbulk.restype = ctypes.c_int
    except (OSError, AttributeError):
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


# getattrlistbulk record: length, returned attrs, error, name ref, devid, objtype, mtime, fileid.
_BULK_HEAD = struct.Struct("<I5IIiIiIqqQ")
_BULK_FILE = struct.Struct("<IqQQI")  # linkcount, allocsize, cloneid, extended flags, clone refcnt
_BULK_FILE_EXACT = struct.Struct("<IqqQI")  # linkcount, allocsize, privatesize, cloneid, refcnt
_BULK_COMMON = (
    ATTR_CMN_NAME | ATTR_CMN_DEVID | ATTR_CMN_OBJTYPE | ATTR_CMN_MODTIME | ATTR_CMN_FILEID
)
_BULK_FILE_ATTRS = ATTR_FILE_LINKCOUNT | ATTR_FILE_ALLOCSIZE
_BULK_FORK = ATTR_CMNEXT_CLONEID | ATTR_CMNEXT_EXT_FLAGS | ATTR_CMNEXT_CLONE_REFCNT
_BULK_FLAGS = FSOPT_ATTR_CMN_EXTENDED | FSOPT_PACK_INVAL_ATTRS
_BULK_BUFFER_BYTES = 128 * 1024
_DEV_MASK = 0xFFFFFFFF
_USED_APFS, _USED_BLOCKS, _USED_LOGICAL = 1, 2, 4


def _bulk_attr_list(fork: int) -> _AttrList:
    return _AttrList(
        bitmapcount=ATTR_BIT_MAP_COUNT,
        reserved=0,
        commonattr=ATTR_CMN_RETURNED_ATTRS | ATTR_CMN_ERROR | _BULK_COMMON,
        volattr=0,
        dirattr=0,
        fileattr=_BULK_FILE_ATTRS,
        forkattr=fork,
    )


_BULK_LIST_REF = ctypes.byref(_bulk_attr_list(_BULK_FORK))
_BULK_LIST_EXACT_REF = ctypes.byref(_bulk_attr_list(_APFS_NEEDED_FORK))


class _DirRecord(NamedTuple):
    """Direct regular files of one directory, plus the names of its subdirectories."""

    file_count: int = 0
    logical_bytes: int = 0
    private_bytes: int = 0
    latest_mtime: float = 0.0
    modes: int = 0
    clones: tuple[tuple[int, int, int, int], ...] = ()  # (dev, clone_id, refcnt, shared)
    # Hardlinked files stay separate so each target counts an inode once:
    links: tuple[tuple[int, int, int, int, int, int], ...] = ()  # (dev, ino, alloc, priv, clone_id, refcnt)
    subdirs: tuple[str, ...] = ()


_EMPTY_RECORD = _DirRecord()


class _DirAccumulator:
    __slots__ = ("count", "logical", "private", "mtime", "modes", "clones", "links", "subdirs")

    def __init__(self) -> None:
        self.count = self.logical = self.private = self.modes = 0
        self.mtime = 0.0
        self.clones: list[tuple[int, int, int, int]] = []
        self.links: list[tuple[int, int, int, int, int, int]] = []
        self.subdirs: list[str] = []

    def add_file(
        self, dev: int, ino: int, nlink: int, mtime: float, alloc: int, priv: int, clone_id: int, refcnt: int, mode: int
    ) -> None:
        self.count += 1
        if mtime > self.mtime:
            self.mtime = mtime
        self.modes |= mode
        if nlink > 1:
            self.links.append((dev, ino, alloc, priv, clone_id, refcnt))
            return
        self.logical += alloc
        self.private += priv
        if refcnt > 1 and alloc > priv and clone_id != 0:
            self.clones.append((dev, clone_id, refcnt, alloc - priv))

    def record(self) -> _DirRecord:
        return _DirRecord(
            self.count,
            self.logical,
            self.private,
            self.mtime,
            self.modes,
            tuple(self.clones),
            tuple(self.links),
            tuple(self.subdirs),
        )


def _add_stat_file(
    acc: _DirAccumulator, path_str: str, st: os.stat_result, apfs_buf: ctypes.Array[ctypes.c_char] | None
) -> None:
    attrs = _query_apfs_file_attrs(os.fsencode(path_str), apfs_buf) if apfs_buf is not None else None
    if attrs is not None:
        alloc, priv, clone_id, refcnt = attrs
        mode = _USED_APFS
    else:
        alloc, kind = _fallback_file_bytes(st)
        priv, clone_id, refcnt = alloc, 0, 0
        mode = _USED_BLOCKS if kind == "posix-blocks" else _USED_LOGICAL
    acc.add_file(
        st.st_dev & _DEV_MASK, st.st_ino, st.st_nlink, float(st.st_mtime), alloc, priv, clone_id, refcnt, mode
    )


def _read_dir_portable(path_str: str, apfs_buf: ctypes.Array[ctypes.c_char] | None) -> _DirRecord:
    """Read one directory with scandir/lstat (and per-file getattrlist when apfs_buf is given)."""
    acc = _DirAccumulator()
    try:
        with os.scandir(path_str) as it:
            for entry in it:
                try:
                    st = entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if stat.S_ISREG(st.st_mode):
                    _add_stat_file(acc, entry.path, st, apfs_buf)
                elif stat.S_ISDIR(st.st_mode):
                    acc.subdirs.append(entry.name)
    except OSError:
        pass
    return acc.record()


def _read_dir_bulk(
    path_str: str,
    bulk_buf: ctypes.Array[ctypes.c_char],
    apfs_buf: ctypes.Array[ctypes.c_char],
    cheap_private_dev: int | None,
) -> _DirRecord | None:
    """Read one directory with getattrlistbulk; None asks the caller for the portable reader.

    Asking APFS for a file's private size walks its extents and dominates scan time. A file
    without EF_MAY_SHARE_BLOCKS on a volume without snapshots is wholly private, so with
    `cheap_private_dev` set only the others pay for that query. The clone refcnt is no
    substitute: it falls back to 1 when a partner is deleted while blocks still count as shared.
    """
    assert _LIBC is not None
    try:
        fd = os.open(path_str, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    except OSError:
        return _EMPTY_RECORD
    cheap = cheap_private_dev is not None
    attr_ref = _BULK_LIST_REF if cheap else _BULK_LIST_EXACT_REF
    file_struct = _BULK_FILE if cheap else _BULK_FILE_EXACT
    need_fork = _BULK_FORK if cheap else _APFS_NEEDED_FORK
    head_size = _BULK_HEAD.size
    acc = _DirAccumulator()
    try:
        while True:
            count = _LIBC.getattrlistbulk(fd, attr_ref, bulk_buf, _BULK_BUFFER_BYTES, _BULK_FLAGS)
            if count == 0:
                return acc.record()
            if count < 0:
                return None
            offset = 0
            for _ in range(count):
                (length, common, _vol, _dir, file_bits, fork_bits, error, name_off, name_len, dev, kind, sec, nsec, ino) = (
                    _BULK_HEAD.unpack_from(bulk_buf, offset)
                )
                if error or (common & _BULK_COMMON) != _BULK_COMMON:
                    return None
                if kind == VREG or kind == VDIR:
                    start = offset + 28 + name_off  # name reference is relative to its own field
                    name = bulk_buf[start : start + name_len - 1]
                if kind == VDIR:
                    acc.subdirs.append(os.fsdecode(name))
                elif kind == VREG:
                    if (file_bits & _BULK_FILE_ATTRS) != _BULK_FILE_ATTRS or (fork_bits & need_fork) != need_fork:
                        return None
                    dev &= _DEV_MASK
                    if cheap:
                        nlink, alloc, clone_id, ext_flags, refcnt = file_struct.unpack_from(bulk_buf, offset + head_size)
                        priv = alloc
                        if alloc and (ext_flags & EF_MAY_SHARE_BLOCKS or refcnt > 1 or dev != cheap_private_dev):
                            attrs = _query_apfs_file_attrs(os.fsencode(path_str) + b"/" + name, apfs_buf)
                            if attrs is None:
                                return None
                            alloc, priv, clone_id, refcnt = attrs
                    else:
                        nlink, alloc, priv, clone_id, refcnt = file_struct.unpack_from(bulk_buf, offset + head_size)
                    if alloc < 0 or priv < 0:
                        return None
                    acc.add_file(dev, ino, nlink, sec + nsec * 1e-9, alloc, priv, clone_id, refcnt, _USED_APFS)
                offset += length
    finally:
        os.close(fd)


def _volume_has_no_snapshots(path: str) -> bool:
    """Return True only when diskutil proves the APFS volume holding path has no snapshots."""
    try:
        df = subprocess.run(["df", "-P", path], capture_output=True, text=True, timeout=10, check=False)
        device = df.stdout.splitlines()[1].split()[0]
        if df.returncode != 0 or not device.startswith("/dev/"):
            return False
        proc = subprocess.run(
            ["diskutil", "apfs", "listSnapshots", "-plist", device], capture_output=True, timeout=10, check=False
        )
        return proc.returncode == 0 and plistlib.loads(proc.stdout).get("Snapshots") == []
    except (OSError, subprocess.SubprocessError, IndexError, ValueError, plistlib.InvalidFileException):
        return False


def default_workers() -> int:
    return max(4, min(16, os.cpu_count() or 4))


class SizeIndex:
    """One parallel walk of the filesystem shared by every (possibly overlapping) measurement."""

    def __init__(self, *, allow_apfs: bool = True, workers: int | None = None, exact_private: bool = False) -> None:
        self._apfs = allow_apfs and _LIBC is not None
        self._workers = workers or default_workers()
        self._exact_private = exact_private
        self._dirs: dict[str, _DirRecord] = {}
        self._reports: dict[str, SizeReport] = {}
        self._cheap_devs: dict[int, bool] = {}
        self._lock = threading.RLock()

    def _cheap_private_dev(self, path_str: str) -> int | None:
        if not self._apfs or self._exact_private:
            return None
        try:
            dev = os.lstat(path_str).st_dev & _DEV_MASK
        except OSError:
            return None
        if dev not in self._cheap_devs:
            self._cheap_devs[dev] = _volume_has_no_snapshots(path_str)
        return dev if self._cheap_devs[dev] else None

    def walk(self, targets: Iterable[str | Path]) -> None:
        """Index every directory below targets that is not indexed yet."""
        with self._lock:
            todo: list[tuple[str, int | None]] = []
            for target in targets:
                path_str = os.fspath(target)
                try:
                    is_dir = stat.S_ISDIR(os.lstat(path_str).st_mode)
                except OSError:
                    continue
                if is_dir and path_str not in self._dirs:
                    todo.append((path_str, self._cheap_private_dev(path_str)))
            if todo:
                self._walk_dirs(todo)

    def walk_quietly(self, targets: Iterable[str | Path]) -> None:
        """Index targets ahead of need; a failure only means measure() walks (and raises) later."""
        try:
            self.walk(targets)
        except Exception:
            pass

    def _walk_dirs(self, todo: list[tuple[str, int | None]]) -> None:
        dirs = self._dirs
        use_apfs = self._apfs
        cond = threading.Condition()
        active = 0
        idle = 0
        errors: list[BaseException] = []

        def worker() -> None:
            nonlocal active, idle
            apfs_buf = ctypes.create_string_buffer(128) if use_apfs else None
            bulk_buf = ctypes.create_string_buffer(_BULK_BUFFER_BYTES) if use_apfs else None
            while True:
                with cond:
                    while not todo and active and not errors:
                        idle += 1
                        cond.wait()
                        idle -= 1
                    if errors or not todo:
                        cond.notify_all()
                        return
                    local = [todo.pop()]
                    active += 1
                try:
                    while local:
                        path_str, cheap_dev = local.pop()
                        if path_str in dirs:
                            continue
                        rec = None
                        if bulk_buf is not None and apfs_buf is not None:
                            rec = _read_dir_bulk(path_str, bulk_buf, apfs_buf, cheap_dev)
                        if rec is None:
                            rec = _read_dir_portable(path_str, apfs_buf)
                        dirs[path_str] = rec
                        prefix = path_str if path_str.endswith("/") else path_str + "/"
                        for name in rec.subdirs:
                            local.append((prefix + name, cheap_dev))
                        if idle and len(local) > 1:
                            half = len(local) // 2
                            with cond:
                                todo.extend(local[:half])
                                cond.notify_all()
                            del local[:half]
                except BaseException as exc:  # surfaced to the caller below
                    errors.append(exc)
                finally:
                    with cond:
                        active -= 1
                        cond.notify_all()

        threads = [threading.Thread(target=worker, daemon=True) for _ in range(self._workers)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        if errors:
            # A partial walk must never be mistaken for a complete one.
            self._dirs.clear()
            raise errors[0]

    def measure(self, target: str | Path) -> SizeReport:
        """Measure logical, private, shared clone and reclaimable bytes for a file or directory."""
        path_str = os.fspath(target)
        with self._lock:
            cached = self._reports.get(path_str)
            if cached is None:
                cached = self._measure(path_str)
                self._reports[path_str] = cached
            return cached

    def _measure(self, path_str: str) -> SizeReport:
        report = SizeReport()
        try:
            top_st = os.lstat(path_str)
        except OSError:
            return report
        latest_mtime = float(top_st.st_mtime)
        records: list[_DirRecord] = []
        if stat.S_ISREG(top_st.st_mode):
            acc = _DirAccumulator()
            _add_stat_file(acc, path_str, top_st, ctypes.create_string_buffer(128) if self._apfs else None)
            records.append(acc.record())
        elif stat.S_ISDIR(top_st.st_mode):
            self.walk([path_str])
            dirs = self._dirs
            stack = [path_str]
            while stack:
                current = stack.pop()
                rec = dirs.get(current, _EMPTY_RECORD)
                records.append(rec)
                if rec.subdirs:
                    prefix = current if current.endswith("/") else current + "/"
                    stack.extend([prefix + name for name in rec.subdirs])

        file_count = logical = private = modes = 0
        groups = report.clone_groups
        seen_inodes: set[tuple[int, int]] = set()

        def add_clone(dev: int, clone_id: int, refcnt: int, shared: int) -> None:
            existing = groups.get((dev, clone_id))
            if existing is None:
                groups[(dev, clone_id)] = CloneGroup(dev, clone_id, refcnt, 1, shared)
            else:
                existing.count += 1
                existing.shared_bytes = max(existing.shared_bytes, shared)
                existing.refcnt = max(existing.refcnt, refcnt)

        for rec in records:
            file_count += rec.file_count
            logical += rec.logical_bytes
            private += rec.private_bytes
            modes |= rec.modes
            if rec.latest_mtime > latest_mtime:
                latest_mtime = rec.latest_mtime
            for clone in rec.clones:
                add_clone(*clone)
            for dev, ino, alloc, priv, clone_id, refcnt in rec.links:
                if (dev, ino) in seen_inodes:
                    continue
                seen_inodes.add((dev, ino))
                logical += alloc
                private += priv
                if refcnt > 1 and alloc > priv and clone_id != 0:
                    add_clone(dev, clone_id, refcnt, alloc - priv)

        report.latest_mtime = latest_mtime
        report.file_count = file_count
        report.logical_bytes = logical
        report.private_bytes = private
        report.reclaimable_bytes = private
        for group in groups.values():
            if group.count >= group.refcnt:
                report.reclaimable_bytes += group.shared_bytes
            else:
                report.shared_clone_bytes += group.shared_bytes
        if modes & _USED_APFS:
            report.sizing_mode = "apfs-clone-aware"
        elif modes & _USED_BLOCKS:
            report.sizing_mode = "posix-blocks"
        elif modes & _USED_LOGICAL:
            report.sizing_mode = "logical-fallback"
        else:
            report.sizing_mode = "apfs-clone-aware" if self._apfs else "posix-blocks"
        return report


def measure_path(target: Path, *, allow_apfs: bool = True) -> SizeReport:
    """Measure one target with a private index (use a shared SizeIndex for several targets)."""
    return SizeIndex(allow_apfs=allow_apfs).measure(target)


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
