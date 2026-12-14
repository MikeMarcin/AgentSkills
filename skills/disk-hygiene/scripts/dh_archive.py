"""Fail-closed cold-archive offload (rsync-ssh and mounted-path) and archive-index ledger."""
from __future__ import annotations

from datetime import datetime
import fnmatch
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
import tempfile
from typing import Any, Callable

from dh_config import ColdArchiveConfig, DiskHygieneConfig
from dh_snapshots import format_iso, utc_now

ARCHIVE_MANIFEST_SCHEMA = "disk-hygiene.archive-manifest.v1"
ARCHIVE_INDEX_SCHEMA = "disk-hygiene.archive-index.v1"
ARCHIVED_QUERY_SCHEMA = "disk-hygiene.archived.v1"

EXTRA_STRIP_PATTERNS = ("node_modules", ".cpm-cache")


class ArchiveError(Exception):
    """Structured fail-closed cold-archive error (local source remains untouched)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _slug(raw: str, max_len: int = 48) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    return cleaned[:max_len] or "item"


def _machine_slug() -> str:
    host = socket.gethostname().split(".")[0]
    return _slug(host, max_len=32)


def _sha256_file(path: Path) -> tuple[str, int]:
    with path.open("rb") as fh:
        digest = hashlib.file_digest(fh, "sha256").hexdigest()
        total = fh.tell()
    return digest, total


def _effective_strip_patterns(config: DiskHygieneConfig) -> list[str]:
    seen: set[str] = set()
    patterns: list[str] = []
    for pat in (*config.build_dir_patterns, *EXTRA_STRIP_PATTERNS):
        if pat not in seen:
            seen.add(pat)
            patterns.append(pat)
    return patterns


def _dir_matches_strip(dir_name: str, rel_posix: str, patterns: list[str]) -> bool:
    for pat in patterns:
        cleaned = pat.strip("/")
        if "/" in cleaned:
            if rel_posix == cleaned or rel_posix.startswith(cleaned + "/"):
                return True
        else:
            if fnmatch.fnmatch(dir_name, cleaned):
                return True
    return False


def _collect_source_files(
    target: Path,
    *,
    strip_builds: bool,
    strip_patterns: list[str],
) -> tuple[dict[str, dict[str, Any]], int]:
    """Walk target (no symlink traversal) and return (rel_posix -> {sha256, size_bytes}, total_bytes)."""
    st = os.lstat(target)
    if stat.S_ISLNK(st.st_mode):
        raise ArchiveError("symlink_source_refused", f"Refusing to archive symlink target: {target}")

    files: dict[str, dict[str, Any]] = {}
    total_bytes = 0

    if stat.S_ISREG(st.st_mode):
        sha, sz = _sha256_file(target)
        files[target.name] = {"sha256": sha, "size_bytes": sz}
        return files, sz

    if not stat.S_ISDIR(st.st_mode):
        raise ArchiveError("unsupported_source_type", f"Unsupported source file type for archiving: {target}")

    stack: list[tuple[Path, str]] = [(target, "")]
    while stack:
        cur_dir, rel_prefix = stack.pop()
        try:
            entries = sorted(os.scandir(cur_dir), key=lambda e: e.name)
        except OSError as exc:
            raise ArchiveError("source_unreadable", f"Failed to read source directory {cur_dir}: {exc}") from exc
        for entry in entries:
            rel_posix = f"{rel_prefix}/{entry.name}" if rel_prefix else entry.name
            try:
                est = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise ArchiveError("source_unreadable", f"Failed to stat {entry.path}: {exc}") from exc
            if stat.S_ISLNK(est.st_mode):
                continue
            if stat.S_ISDIR(est.st_mode):
                if strip_builds and _dir_matches_strip(entry.name, rel_posix, strip_patterns):
                    continue
                stack.append((Path(entry.path), rel_posix))
            elif stat.S_ISREG(est.st_mode):
                sha, sz = _sha256_file(Path(entry.path))
                files[rel_posix] = {"sha256": sha, "size_bytes": sz}
                total_bytes += sz

    return dict(sorted(files.items())), total_bytes


def is_mounted_nonroot_destination(dest_root: Path) -> bool:
    """Return True if dest_root or an existing ancestor strictly below filesystem root is a mountpoint."""
    try:
        resolved = dest_root.resolve()
    except OSError:
        resolved = dest_root
    fs_root = Path(resolved.anchor)
    probe = resolved
    while probe != fs_root:
        if os.path.ismount(str(probe)):
            return True
        if probe.parent == probe:
            break
        probe = probe.parent
    return False


def preflight_mounted_path(
    archive_root: Path,
    *,
    payload_bytes: int,
    cold_cfg: ColdArchiveConfig,
) -> dict[str, Any]:
    """Fail-closed preflight for mounted-path cold archive destinations."""
    if not archive_root.exists() or not archive_root.is_dir():
        raise ArchiveError(
            "destination_unreachable",
            f"Cold-archive destination directory is missing or unreachable: {archive_root}",
        )
    if cold_cfg.require_mountpoint and not is_mounted_nonroot_destination(archive_root):
        raise ArchiveError(
            "destination_not_mounted",
            f"Cold-archive destination {archive_root} is not on a mounted non-root volume "
            "(require_mountpoint=true); refusing to write to local root filesystem.",
        )
    if not os.access(archive_root, os.W_OK):
        raise ArchiveError(
            "destination_not_writable",
            f"Cold-archive destination is not writable: {archive_root}",
        )
    usage = shutil.disk_usage(archive_root)
    needed = payload_bytes + cold_cfg.min_free_bytes
    if usage.free < needed:
        raise ArchiveError(
            "insufficient_destination_space",
            f"Cold-archive destination {archive_root} has {usage.free} bytes free, "
            f"below required {needed} bytes (payload {payload_bytes} + reserve {cold_cfg.min_free_bytes}).",
        )
    return {"free_bytes": usage.free, "needed_bytes": needed}


def _allocate_mounted_dest(
    archive_root: Path,
    *,
    machine: str,
    date_str: str,
    category: str,
    item_slug: str,
) -> Path:
    parent = archive_root / machine / date_str / _slug(category, max_len=32)
    parent.mkdir(parents=True, exist_ok=True)
    candidate = parent / item_slug
    suffix = 1
    while candidate.exists():
        candidate = parent / f"{item_slug}-{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def verify_mounted_archive(
    dest_dir: Path,
    *,
    expected_files: dict[str, dict[str, Any]],
    expected_manifest_sha256: str,
) -> dict[str, Any]:
    """Re-read manifest.json and every payload file at mounted destination and verify SHA-256."""
    manifest_path = dest_dir / "manifest.json"
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ArchiveError("checksum_verification_failed", f"Archive manifest missing at {manifest_path}")

    actual_manifest_sha, _ = _sha256_file(manifest_path)
    if actual_manifest_sha != expected_manifest_sha256:
        raise ArchiveError(
            "checksum_verification_failed",
            f"Archive manifest SHA-256 mismatch at {manifest_path}: "
            f"expected {expected_manifest_sha256}, got {actual_manifest_sha}",
        )

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ArchiveError("checksum_verification_failed", f"Failed to parse archive manifest: {exc}") from exc

    manifest_files = manifest.get("files")
    if not isinstance(manifest_files, dict) or set(manifest_files.keys()) != set(expected_files.keys()):
        raise ArchiveError("checksum_verification_failed", "Archive manifest file list does not match source snapshot.")

    payload_root = dest_dir / "payload"
    for rel_posix, exp_meta in expected_files.items():
        dest_file = payload_root / Path(rel_posix)
        if not dest_file.is_file() or dest_file.is_symlink():
            raise ArchiveError("checksum_verification_failed", f"Archived payload file missing: {dest_file}")
        actual_sha, actual_size = _sha256_file(dest_file)
        if actual_sha != exp_meta["sha256"] or actual_size != int(exp_meta["size_bytes"]):
            raise ArchiveError(
                "checksum_verification_failed",
                f"Checksum mismatch for archived file {rel_posix}: "
                f"expected {exp_meta['sha256']} ({exp_meta['size_bytes']}B), got {actual_sha} ({actual_size}B)",
            )
    return manifest


def _parse_rsync_ssh_target(raw_target: str) -> tuple[str, str]:
    if ":" not in raw_target:
        raise ArchiveError(
            "invalid_archive_target",
            f"rsync-ssh target must be '<host>:<remote_root>', got {raw_target!r}.",
        )
    host, remote_root = raw_target.split(":", 1)
    host = host.strip()
    remote_root = remote_root.strip().rstrip("/")
    if not host or not remote_root or not remote_root.startswith("/"):
        raise ArchiveError(
            "invalid_archive_target",
            f"rsync-ssh target requires non-empty host and absolute remote_root, got {raw_target!r}.",
        )
    return host, remote_root


def _run_ssh(
    host: str,
    remote_cmd: str,
    *,
    ssh_options: tuple[str, ...],
    timeout: float = 30.0,
    stdin_bytes: bytes | None = None,
) -> subprocess.CompletedProcess[str]:
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        raise ArchiveError("ssh_missing", "ssh command not found on PATH for rsync-ssh cold archive.")
    cmd = [ssh_bin, "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", *ssh_options, host, remote_cmd]
    try:
        if stdin_bytes is not None:
            raw = subprocess.run(cmd, input=stdin_bytes, capture_output=True, timeout=timeout, check=False)
            return subprocess.CompletedProcess(
                args=raw.args,
                returncode=raw.returncode,
                stdout=raw.stdout.decode("utf-8", errors="replace"),
                stderr=raw.stderr.decode("utf-8", errors="replace"),
            )
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ArchiveError("destination_unreachable", f"SSH command failed for {host}: {exc}") from exc


def _parse_df_pk_free_bytes(stdout: str) -> int | None:
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    if len(lines) < 2:
        return None
    parts = lines[-1].split()
    # POSIX df -Pk columns: Filesystem 1024-blocks Used Available Capacity Mounted-on
    if len(parts) < 5:
        return None
    try:
        avail_kib = int(parts[3])
        return avail_kib * 1024 if avail_kib >= 0 else None
    except ValueError:
        return None


def _execute_rsync_ssh_offload(
    *,
    target: Path,
    category: str,
    machine: str,
    date_str: str,
    item_slug: str,
    archived_at: datetime,
    expected_files: dict[str, dict[str, Any]],
    payload_bytes: int,
    strip_builds: bool,
    stripped_patterns: list[str],
    cold_cfg: ColdArchiveConfig,
) -> tuple[str, str]:
    """Transfer via rsync over SSH, write manifest.json, and verify remote SHA-256 checksums."""
    rsync_bin = shutil.which("rsync")
    if not rsync_bin:
        raise ArchiveError("rsync_missing", "rsync command not found on PATH for rsync-ssh cold archive.")

    host, remote_root = _parse_rsync_ssh_target(cold_cfg.target)

    # 1. Preflight reachability + free space via ssh df -Pk
    df_proc = _run_ssh(host, f"df -Pk {shlex.quote(remote_root)}", ssh_options=cold_cfg.ssh_options, timeout=20.0)
    if df_proc.returncode != 0:
        raise ArchiveError(
            "destination_unreachable",
            f"Cold-archive SSH host/path unreachable ({host}:{remote_root}): {df_proc.stderr.strip() or df_proc.returncode}",
        )
    free_bytes = _parse_df_pk_free_bytes(df_proc.stdout)
    if free_bytes is None:
        raise ArchiveError(
            "destination_unreachable",
            f"Unable to parse free space from remote df -Pk output on {host}:{remote_root}.",
        )
    needed = payload_bytes + cold_cfg.min_free_bytes
    if free_bytes < needed:
        raise ArchiveError(
            "insufficient_destination_space",
            f"Remote cold-archive {host}:{remote_root} has {free_bytes} bytes free, below required {needed} bytes.",
        )

    # 2. Allocate unique remote destination directory
    stamp_suffix = archived_at.strftime("%H%M%SZ")
    remote_dest = f"{remote_root}/{machine}/{date_str}/{_slug(category, max_len=32)}/{item_slug}-{stamp_suffix}"
    remote_payload = f"{remote_dest}/payload"
    mk_proc = _run_ssh(host, f"mkdir -p {shlex.quote(remote_payload)}", ssh_options=cold_cfg.ssh_options, timeout=20.0)
    if mk_proc.returncode != 0:
        raise ArchiveError(
            "destination_unreachable",
            f"Failed to create remote archive directory {host}:{remote_payload}: {mk_proc.stderr.strip()}",
        )

    # 3. Transfer payload using rsync -a --partial --checksum (with --exclude when strip_builds)
    rsync_cmd = [rsync_bin, "-a", "--partial", "--checksum"]
    ssh_transport = " ".join(
        ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", *(shlex.quote(o) for o in cold_cfg.ssh_options)]
    )
    rsync_cmd.extend(["-e", ssh_transport])
    if strip_builds:
        for pat in stripped_patterns:
            cleaned = pat.strip("/")
            rsync_cmd.extend(["--exclude", f"{cleaned}/"])
    if target.is_dir():
        rsync_cmd.extend([str(target) + "/", f"{host}:{remote_payload}/"])
    else:
        rsync_cmd.extend([str(target), f"{host}:{remote_payload}/"])

    try:
        rs_proc = subprocess.run(rsync_cmd, capture_output=True, text=True, timeout=7200, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ArchiveError("transfer_failed", f"rsync transfer failed: {exc}") from exc
    if rs_proc.returncode != 0:
        raise ArchiveError(
            "transfer_failed",
            f"rsync exited {rs_proc.returncode}: {(rs_proc.stderr or rs_proc.stdout).strip()}",
        )

    # 4. Write manifest.json and upload via rsync --checksum
    archive_uri = f"ssh://{host}{remote_dest}"
    manifest_obj = {
        "schema": ARCHIVE_MANIFEST_SCHEMA,
        "archived_at": format_iso(archived_at),
        "machine": machine,
        "backend": "rsync-ssh",
        "original_path": str(target),
        "category": category,
        "archive_uri": archive_uri,
        "strip_builds": strip_builds,
        "stripped_patterns": stripped_patterns if strip_builds else [],
        "file_count": len(expected_files),
        "payload_bytes": payload_bytes,
        "files": expected_files,
    }
    manifest_bytes = (json.dumps(manifest_obj, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()

    with tempfile.TemporaryDirectory() as tmp_td:
        local_manifest = Path(tmp_td) / "manifest.json"
        local_manifest.write_bytes(manifest_bytes)
        m_cmd = [
            rsync_bin,
            "-a",
            "--checksum",
            "-e",
            ssh_transport,
            str(local_manifest),
            f"{host}:{remote_dest}/manifest.json",
        ]
        m_proc = subprocess.run(m_cmd, capture_output=True, text=True, timeout=60, check=False)
        if m_proc.returncode != 0:
            raise ArchiveError(
                "transfer_failed",
                f"Failed to transfer archive manifest.json: {(m_proc.stderr or m_proc.stdout).strip()}",
            )

    # 5. Verify remote manifest.json + every payload file SHA-256 over SSH before deleting local copy.
    _verify_remote_ssh_archive(
        host=host,
        remote_dest=remote_dest,
        expected_files=expected_files,
        manifest_sha256=manifest_sha256,
        cold_cfg=cold_cfg,
    )
    return archive_uri, manifest_sha256


def _unescape_checksum_filename(raw: str) -> str:
    """Decode GNU sha256sum / Perl shasum backslash escapes (\\n, \\r, \\\\)."""
    out: list[str] = []
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if ch == "\\" and i + 1 < n:
            nxt = raw[i + 1]
            if nxt == "n":
                out.append("\n")
                i += 2
                continue
            if nxt == "r":
                out.append("\r")
                i += 2
                continue
            if nxt == "\\":
                out.append("\\")
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _parse_sha256_output_line(line: str) -> tuple[str, str] | None:
    """Parse one line of GNU sha256sum or shasum -a 256 output, preserving hostile filenames."""
    raw = line.rstrip("\r\n")
    if not raw:
        return None
    escaped = raw.startswith("\\")
    body = raw[1:] if escaped else raw
    if len(body) < 67 or body[64] != " " or body[65] not in (" ", "*"):
        return None
    digest = body[:64].lower()
    if any(c not in "0123456789abcdef" for c in digest):
        return None
    fname = body[66:]
    if escaped:
        fname = _unescape_checksum_filename(fname)
    return fname, digest


def _verify_remote_ssh_archive(
    *,
    host: str,
    remote_dest: str,
    expected_files: dict[str, dict[str, Any]],
    manifest_sha256: str,
    cold_cfg: ColdArchiveConfig,
) -> None:
    """Verify remote manifest.json and every payload file SHA-256 over SSH."""
    rel_targets = ["manifest.json", *[f"payload/{rel}" for rel in sorted(expected_files)]]
    quoted_dest = shlex.quote(remote_dest)
    py_hasher = "\n".join(
        [
            "import hashlib, sys",
            "out = sys.stdout.buffer",
            "for p in sys.stdin.buffer.read().split(b'\\0'):",
            "    if not p:",
            "        continue",
            "    h = hashlib.sha256()",
            "    with open(p, 'rb') as f:",
            "        for chunk in iter(lambda: f.read(1048576), b''):",
            "            h.update(chunk)",
            "    out.write(h.hexdigest().encode() + b'\\0' + p + b'\\0')",
        ]
    )
    verify_cmd = (
        f"cd {quoted_dest} && "
        f"(if command -v python3 >/dev/null 2>&1; then printf 'NULFMT\\0'; python3 -c {shlex.quote(py_hasher)}; "
        "elif command -v sha256sum >/dev/null 2>&1; then xargs -0 sha256sum; "
        "elif command -v shasum >/dev/null 2>&1; then xargs -0 shasum -a 256; "
        "else exit 127; fi)"
    )
    stdin_payload = b"\0".join(rel.encode("utf-8") for rel in rel_targets) + b"\0"
    v_proc = _run_ssh(
        host,
        verify_cmd,
        ssh_options=cold_cfg.ssh_options,
        timeout=3600.0,
        stdin_bytes=stdin_payload,
    )
    if v_proc.returncode != 0:
        raise ArchiveError(
            "checksum_verification_failed",
            f"Remote checksum verification failed on {host}:{remote_dest}: {v_proc.stderr.strip() or v_proc.returncode}",
        )

    remote_hashes: dict[str, str] = {}
    if v_proc.stdout.startswith("NULFMT\0"):
        tokens = v_proc.stdout[len("NULFMT\0") :].split("\0")
        for idx in range(0, len(tokens) - 1, 2):
            digest = tokens[idx].lower()
            fname = tokens[idx + 1]
            if digest and fname:
                remote_hashes[fname] = digest
    else:
        for line in v_proc.stdout.splitlines():
            parsed = _parse_sha256_output_line(line)
            if parsed is None:
                continue
            fname, digest = parsed
            remote_hashes[fname] = digest

    if remote_hashes.get("manifest.json") != manifest_sha256:
        raise ArchiveError(
            "checksum_verification_failed",
            f"Remote manifest.json SHA-256 mismatch: expected {manifest_sha256}, got {remote_hashes.get('manifest.json')}",
        )
    for rel, meta in expected_files.items():
        key = f"payload/{rel}"
        if remote_hashes.get(key) != meta["sha256"]:
            raise ArchiveError(
                "checksum_verification_failed",
                f"Remote checksum mismatch for {key}: expected {meta['sha256']}, got {remote_hashes.get(key)}",
            )


def _execute_ssh_tar_offload(
    *,
    target: Path,
    category: str,
    machine: str,
    date_str: str,
    item_slug: str,
    archived_at: datetime,
    expected_files: dict[str, dict[str, Any]],
    payload_bytes: int,
    strip_builds: bool,
    stripped_patterns: list[str],
    cold_cfg: ColdArchiveConfig,
) -> tuple[str, str]:
    """Stream PAX tar payload + manifest over SSH (works when remote rsync service is disabled) and verify SHA-256."""
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        raise ArchiveError("ssh_missing", "ssh command not found on PATH for ssh-tar cold archive.")

    host, remote_root = _parse_rsync_ssh_target(cold_cfg.target)

    # 1. Preflight reachability + free space via ssh df -Pk
    df_proc = _run_ssh(host, f"df -Pk {shlex.quote(remote_root)}", ssh_options=cold_cfg.ssh_options, timeout=20.0)
    if df_proc.returncode != 0:
        raise ArchiveError(
            "destination_unreachable",
            f"Cold-archive SSH host/path unreachable ({host}:{remote_root}): {df_proc.stderr.strip() or df_proc.returncode}",
        )
    free_bytes = _parse_df_pk_free_bytes(df_proc.stdout)
    if free_bytes is None:
        raise ArchiveError(
            "destination_unreachable",
            f"Unable to parse free space from remote df -Pk output on {host}:{remote_root}.",
        )
    needed = payload_bytes + cold_cfg.min_free_bytes
    if free_bytes < needed:
        raise ArchiveError(
            "insufficient_destination_space",
            f"Remote cold-archive {host}:{remote_root} has {free_bytes} bytes free, below required {needed} bytes.",
        )

    # 2. Allocate unique remote destination directory
    stamp_suffix = archived_at.strftime("%H%M%SZ")
    remote_dest = f"{remote_root}/{machine}/{date_str}/{_slug(category, max_len=32)}/{item_slug}-{stamp_suffix}"
    remote_payload = f"{remote_dest}/payload"
    mk_proc = _run_ssh(host, f"mkdir -p {shlex.quote(remote_payload)}", ssh_options=cold_cfg.ssh_options, timeout=20.0)
    if mk_proc.returncode != 0:
        raise ArchiveError(
            "destination_unreachable",
            f"Failed to create remote archive directory {host}:{remote_payload}: {mk_proc.stderr.strip()}",
        )

    archive_uri = f"ssh://{host}{remote_dest}"
    manifest_obj = {
        "schema": ARCHIVE_MANIFEST_SCHEMA,
        "archived_at": format_iso(archived_at),
        "machine": machine,
        "backend": "ssh-tar",
        "original_path": str(target),
        "category": category,
        "archive_uri": archive_uri,
        "strip_builds": strip_builds,
        "stripped_patterns": stripped_patterns if strip_builds else [],
        "file_count": len(expected_files),
        "payload_bytes": payload_bytes,
        "files": expected_files,
    }
    manifest_bytes = (json.dumps(manifest_obj, indent=2, sort_keys=True) + "\n").encode("utf-8")
    manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()

    # 3. Stream manifest.json and every verified non-stripped regular file into remote tar -xf -
    ssh_cmd = [
        ssh_bin,
        "-o",
        "BatchMode=yes",
        "-o",
        "ConnectTimeout=10",
        *cold_cfg.ssh_options,
        host,
        f"tar -C {shlex.quote(remote_dest)} -xf -",
    ]
    proc = subprocess.Popen(ssh_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None
    try:
        with tarfile.open(fileobj=proc.stdin, mode="w|", format=tarfile.PAX_FORMAT) as tf:
            m_info = tarfile.TarInfo(name="manifest.json")
            m_info.size = len(manifest_bytes)
            m_info.mode = 0o644
            m_info.mtime = int(archived_at.timestamp())
            tf.addfile(m_info, io.BytesIO(manifest_bytes))

            for rel_posix in sorted(expected_files):
                src_file = target if target.is_file() else (target / Path(rel_posix))
                st = os.lstat(src_file)
                info = tarfile.TarInfo(name=f"payload/{rel_posix}")
                info.size = st.st_size
                info.mode = stat.S_IMODE(st.st_mode) | 0o400
                info.mtime = int(st.st_mtime)
                with src_file.open("rb") as fh:
                    tf.addfile(info, fh)
        proc.stdin.close()
        proc.stdin = None
        out_b, err_b = proc.communicate(timeout=7200)
    except Exception as exc:
        proc.kill()
        for pipe in (proc.stdin, proc.stdout, proc.stderr):
            if pipe is not None:
                try:
                    pipe.close()
                except OSError:
                    pass
        proc.wait()
        raise ArchiveError("transfer_failed", f"ssh-tar stream failed: {exc}") from exc

    if proc.returncode != 0:
        msg = (err_b or out_b).decode("utf-8", errors="replace").strip()
        raise ArchiveError("transfer_failed", f"ssh-tar exited {proc.returncode}: {msg}")

    # 4. Verify remote manifest.json + every payload file SHA-256 over SSH before deleting local copy.
    _verify_remote_ssh_archive(
        host=host,
        remote_dest=remote_dest,
        expected_files=expected_files,
        manifest_sha256=manifest_sha256,
        cold_cfg=cold_cfg,
    )
    return archive_uri, manifest_sha256


def append_archive_index(index_path: Path, record: dict[str, Any]) -> None:
    """Append one compact JSONL archive ledger record atomically."""
    index_path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    with index_path.open("a", encoding="utf-8") as fh:
        fh.write(line)
        fh.flush()
        os.fsync(fh.fileno())


def query_archive_index(
    index_path: Path,
    *,
    search: str | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    """Query local archive-index.jsonl with optional case-insensitive substring search."""
    entries: list[dict[str, Any]] = []
    if index_path.is_file():
        term = search.strip().lower() if search else None
        for raw_line in index_path.read_text(encoding="utf-8").splitlines():
            raw_line = raw_line.strip()
            if not raw_line:
                continue
            try:
                rec = json.loads(raw_line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            if term:
                haystack = " ".join(
                    str(rec.get(k, ""))
                    for k in ("original_path", "archive_uri", "category", "backend", "manifest_sha256", "archived_at")
                ).lower()
                if term not in haystack:
                    continue
            entries.append(rec)

    entries.reverse()  # most recent first
    if limit is not None and limit >= 0:
        entries = entries[:limit]
    return {
        "ok": True,
        "schema": ARCHIVED_QUERY_SCHEMA,
        "archive_index_path": str(index_path),
        "query": search,
        "count": len(entries),
        "entries": entries,
    }


def _remove_local_after_verify(target: Path, *, category: str, repo_root: Path | None) -> None:
    if category == "worktree" and repo_root is not None and repo_root.is_dir():
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "worktree", "remove", "--force", str(target)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0:
            raise ArchiveError(
                "local_removal_failed",
                f"Archive verified, but git worktree remove failed: {proc.stderr.strip()}",
            )
        return
    st = os.lstat(target)
    if stat.S_ISLNK(st.st_mode):
        raise ArchiveError("symlink_source_refused", f"Refusing to follow symlink at removal time: {target}")
    if stat.S_ISDIR(st.st_mode):
        resolved_target = target.resolve()

        def _handle_readonly(func: Any, path_str: str, _exc: Any) -> None:
            p = Path(path_str)
            try:
                p.resolve().relative_to(resolved_target)
            except ValueError:
                raise
            for candidate in (p.parent, p):
                try:
                    os.chmod(candidate, os.lstat(candidate).st_mode | stat.S_IWUSR | stat.S_IXUSR)
                except OSError:
                    pass
            func(path_str)

        if sys.version_info >= (3, 12):
            shutil.rmtree(target, onexc=_handle_readonly)
        else:
            shutil.rmtree(target, onerror=_handle_readonly)
    else:
        target.unlink()


def execute_archive_and_remove(
    *,
    target: Path,
    category: str,
    strip_builds: bool,
    estimated_reclaim_bytes: int,
    config: DiskHygieneConfig,
    repo_root: Path | None = None,
    now: datetime | None = None,
    _post_copy_hook: Callable[[Path], None] | None = None,
) -> dict[str, Any]:
    """Execute fail-closed copy -> verify -> delete offload and append archive-index.jsonl."""
    cold_cfg = config.cold_archive
    if cold_cfg is None:
        raise ArchiveError("cold_archive_not_configured", "cold_archive destination is not configured.")

    archived_at = now or utc_now()
    machine = _machine_slug()
    date_str = archived_at.strftime("%Y-%m-%d")
    item_slug = _slug(target.name)
    strip_patterns = _effective_strip_patterns(config) if strip_builds else []

    expected_files, payload_bytes = _collect_source_files(
        target,
        strip_builds=strip_builds,
        strip_patterns=strip_patterns,
    )

    if cold_cfg.backend == "mounted-path":
        archive_root = Path(os.path.expanduser(cold_cfg.target))
        preflight_mounted_path(archive_root, payload_bytes=payload_bytes, cold_cfg=cold_cfg)
        dest_dir = _allocate_mounted_dest(
            archive_root,
            machine=machine,
            date_str=date_str,
            category=category,
            item_slug=item_slug,
        )
        payload_root = dest_dir / "payload"
        payload_root.mkdir(parents=True, exist_ok=True)

        # Copy all non-stripped regular files preserving relative paths
        if target.is_file():
            shutil.copy2(target, payload_root / target.name)
        else:
            for rel_posix in expected_files:
                src_file = target / Path(rel_posix)
                dst_file = payload_root / Path(rel_posix)
                dst_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dst_file)

        archive_uri = str(dest_dir.resolve())
        manifest_obj = {
            "schema": ARCHIVE_MANIFEST_SCHEMA,
            "archived_at": format_iso(archived_at),
            "machine": machine,
            "backend": "mounted-path",
            "original_path": str(target),
            "category": category,
            "archive_uri": archive_uri,
            "strip_builds": strip_builds,
            "stripped_patterns": strip_patterns,
            "file_count": len(expected_files),
            "payload_bytes": payload_bytes,
            "files": expected_files,
        }
        manifest_bytes = (json.dumps(manifest_obj, indent=2, sort_keys=True) + "\n").encode("utf-8")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        manifest_path = dest_dir / "manifest.json"
        tmp_manifest = dest_dir / ".manifest.json.tmp"
        tmp_manifest.write_bytes(manifest_bytes)
        os.replace(tmp_manifest, manifest_path)

        if _post_copy_hook is not None:
            _post_copy_hook(dest_dir)

        # Re-read and verify every file & manifest SHA-256 BEFORE deleting local copy
        verify_mounted_archive(
            dest_dir,
            expected_files=expected_files,
            expected_manifest_sha256=manifest_sha256,
        )

    elif cold_cfg.backend == "rsync-ssh":
        archive_uri, manifest_sha256 = _execute_rsync_ssh_offload(
            target=target,
            category=category,
            machine=machine,
            date_str=date_str,
            item_slug=item_slug,
            archived_at=archived_at,
            expected_files=expected_files,
            payload_bytes=payload_bytes,
            strip_builds=strip_builds,
            stripped_patterns=strip_patterns,
            cold_cfg=cold_cfg,
        )
    elif cold_cfg.backend == "ssh-tar":
        archive_uri, manifest_sha256 = _execute_ssh_tar_offload(
            target=target,
            category=category,
            machine=machine,
            date_str=date_str,
            item_slug=item_slug,
            archived_at=archived_at,
            expected_files=expected_files,
            payload_bytes=payload_bytes,
            strip_builds=strip_builds,
            stripped_patterns=strip_patterns,
            cold_cfg=cold_cfg,
        )
    else:
        raise ArchiveError("unsupported_backend", f"Unsupported cold_archive backend: {cold_cfg.backend!r}")

    # Verification succeeded -> delete local copy
    _remove_local_after_verify(target, category=category, repo_root=repo_root)

    ledger_record = {
        "schema": ARCHIVE_INDEX_SCHEMA,
        "original_path": str(target),
        "archived_at": format_iso(archived_at),
        "archive_uri": archive_uri,
        "category": category,
        "backend": cold_cfg.backend,
        "bytes_freed": int(estimated_reclaim_bytes),
        "payload_bytes": payload_bytes,
        "file_count": len(expected_files),
        "stripped_patterns": strip_patterns,
        "manifest_sha256": manifest_sha256,
    }
    append_archive_index(config.archive_index_path, ledger_record)
    return ledger_record
