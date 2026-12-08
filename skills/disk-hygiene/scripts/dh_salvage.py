"""Compact source-only worktree salvage bundles with SHA-256 verification and TTL."""
from __future__ import annotations

from datetime import datetime, timedelta
import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile
from typing import Any

from dh_config import DiskHygieneConfig
from dh_snapshots import format_iso, utc_now

SALVAGE_MANIFEST_SCHEMA = "disk-hygiene.salvage-manifest.v1"


class SalvageError(Exception):
    """Raised when salvage creation or verification fails (leaves source worktree untouched)."""


def _slug(raw: str, max_len: int = 40) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-._")
    return (cleaned[:max_len] or "item")


def _sha256_file(path: Path) -> tuple[str, int]:
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def _run_git_bytes(cwd: Path, args: list[str], *, timeout: float = 60.0) -> subprocess.CompletedProcess[bytes]:
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    try:
        return subprocess.run(
            ["git", "--no-optional-locks", "-C", str(cwd), *args],
            env=env,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise SalvageError(f"git {' '.join(args)} failed: {exc}") from exc


def _is_excluded_build_rel(rel_posix: str, build_patterns: tuple[str, ...]) -> bool:
    parts = Path(rel_posix).parts
    if not parts:
        return False
    if parts[0] == ".git":
        return True
    # Only exclude paths inside a directory matching a configured build pattern.
    dir_parts = parts[:-1]
    for pat in build_patterns:
        if "/" in pat:
            prefix = pat.strip("/")
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
        else:
            if any(fnmatch.fnmatch(seg, pat) for seg in dir_parts):
                return True
    return False


def _allocate_salvage_dir(salvage_root: Path, repo_name: str, wt_name: str, created_at: datetime) -> Path:
    salvage_root.mkdir(parents=True, exist_ok=True)
    stamp = created_at.strftime("%Y%m%dT%H%M%SZ")
    base_name = f"{stamp}-{_slug(repo_name)}-{_slug(wt_name)}"
    candidate = salvage_root / base_name
    suffix = 1
    while candidate.exists():
        candidate = salvage_root / f"{base_name}-{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def verify_salvage_bundle(bundle_dir: Path, *, repo_root: Path | None = None) -> dict[str, Any]:
    """Re-read manifest.json and verify SHA-256 and integrity of every listed salvage artifact."""
    manifest_path = bundle_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SalvageError(f"Salvage manifest missing at {manifest_path}")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SalvageError(f"Failed to parse salvage manifest at {manifest_path}: {exc}") from exc

    if not isinstance(manifest, dict) or manifest.get("schema") != SALVAGE_MANIFEST_SCHEMA:
        raise SalvageError(f"Invalid salvage manifest schema in {manifest_path}")

    artifacts = manifest.get("artifacts")
    if not isinstance(artifacts, dict):
        raise SalvageError("Salvage manifest missing 'artifacts' object")

    for rel_name, meta in artifacts.items():
        if not isinstance(rel_name, str) or "/" in rel_name or "\\" in rel_name or rel_name in {".", ".."}:
            raise SalvageError(f"Unsafe artifact name in manifest: {rel_name!r}")
        if not isinstance(meta, dict) or not isinstance(meta.get("sha256"), str):
            raise SalvageError(f"Malformed artifact checksum entry for {rel_name!r}")
        art_path = bundle_dir / rel_name
        if not art_path.is_file() or art_path.is_symlink():
            raise SalvageError(f"Missing salvage artifact: {art_path}")
        actual_sha, actual_size = _sha256_file(art_path)
        if actual_sha != meta["sha256"]:
            raise SalvageError(
                f"SHA-256 mismatch for salvage artifact {rel_name}: expected {meta['sha256']}, got {actual_sha}"
            )
        if meta.get("size_bytes") is not None and actual_size != int(meta["size_bytes"]):
            raise SalvageError(
                f"Size mismatch for salvage artifact {rel_name}: expected {meta['size_bytes']}, got {actual_size}"
            )
        if rel_name == "untracked.tar.gz":
            try:
                with tarfile.open(art_path, "r:gz") as tf:
                    tf.getnames()
            except (OSError, tarfile.TarError) as exc:
                raise SalvageError(f"Corrupt untracked.tar.gz archive: {exc}") from exc
        elif rel_name == "commits.bundle" and repo_root is not None and repo_root.is_dir():
            verify_proc = _run_git_bytes(repo_root, ["bundle", "verify", str(art_path)])
            if verify_proc.returncode != 0:
                stderr = verify_proc.stderr.decode("utf-8", errors="replace").strip()
                raise SalvageError(f"git bundle verify failed: {stderr}")

    return manifest


def create_salvage_bundle(
    *,
    repo_root: Path,
    repo_name: str,
    wt_path: Path,
    branch: str | None,
    head_sha: str | None,
    default_ref: str | None,
    config: DiskHygieneConfig,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Create and verify a compact source-only salvage bundle for a dirty/unmerged worktree."""
    created_at = now or utc_now()
    ttl_days = config.thresholds.salvage_ttl_days
    expires_at = created_at + timedelta(days=ttl_days)

    bundle_dir = _allocate_salvage_dir(config.salvage_root, repo_name, wt_path.name, created_at)
    artifacts: dict[str, dict[str, Any]] = {}
    untracked_files: list[str] = []
    unmerged_commit_count = 0

    # 1. commits.bundle for unmerged commits when present
    if head_sha:
        need_bundle = False
        rev_args: list[str] = []
        if default_ref:
            cnt_proc = _run_git_bytes(repo_root, ["rev-list", "--count", f"{default_ref}..{head_sha}"])
            if cnt_proc.returncode == 0:
                try:
                    unmerged_commit_count = int(cnt_proc.stdout.decode("utf-8").strip() or "0")
                except ValueError:
                    unmerged_commit_count = 0
                if unmerged_commit_count > 0:
                    need_bundle = True
                    ref_spec = f"refs/heads/{branch}" if branch else "HEAD"
                    rev_args = [ref_spec, f"^{default_ref}"]
        else:
            need_bundle = True
            rev_args = [f"refs/heads/{branch}" if branch else "HEAD"]

        if need_bundle:
            bundle_file = bundle_dir / "commits.bundle"
            b_proc = _run_git_bytes(wt_path, ["bundle", "create", str(bundle_file), *rev_args])
            if b_proc.returncode != 0:
                # Fallback to HEAD if branch ref check fails
                fallback_args = ["HEAD", f"^{default_ref}"] if default_ref else ["HEAD"]
                b_proc = _run_git_bytes(wt_path, ["bundle", "create", str(bundle_file), *fallback_args])
            if b_proc.returncode != 0:
                stderr = b_proc.stderr.decode("utf-8", errors="replace").strip()
                raise SalvageError(f"git bundle create failed for {wt_path}: {stderr}")
            sha, sz = _sha256_file(bundle_file)
            artifacts["commits.bundle"] = {
                "sha256": sha,
                "size_bytes": sz,
                "commit_count": unmerged_commit_count,
            }

    # 2. working-tree.patch for tracked modifications (staged + unstaged vs HEAD)
    diff_proc = _run_git_bytes(wt_path, ["diff", "--binary", "HEAD"])
    if diff_proc.returncode != 0:
        stderr = diff_proc.stderr.decode("utf-8", errors="replace").strip()
        raise SalvageError(f"git diff HEAD failed for {wt_path}: {stderr}")
    if diff_proc.stdout:
        patch_file = bundle_dir / "working-tree.patch"
        patch_file.write_bytes(diff_proc.stdout)
        sha, sz = _sha256_file(patch_file)
        artifacts["working-tree.patch"] = {"sha256": sha, "size_bytes": sz}

    # 3. untracked.tar.gz for non-ignored untracked files ONLY (never ignored builds/caches)
    ls_proc = _run_git_bytes(wt_path, ["ls-files", "--others", "--exclude-standard", "-z"])
    if ls_proc.returncode != 0:
        stderr = ls_proc.stderr.decode("utf-8", errors="replace").strip()
        raise SalvageError(f"git ls-files failed for {wt_path}: {stderr}")

    raw_entries = [item for item in ls_proc.stdout.split(b"\x00") if item]
    wt_resolved = wt_path.resolve()
    for raw_rel in raw_entries:
        rel_str = os.fsdecode(raw_rel)
        if _is_excluded_build_rel(rel_str, config.build_dir_patterns):
            continue
        candidate = wt_path / rel_str
        try:
            st = os.lstat(candidate)
        except OSError:
            continue
        if not stat.S_ISREG(st.st_mode):
            continue
        try:
            candidate.resolve().relative_to(wt_resolved)
        except (OSError, ValueError):
            continue
        untracked_files.append(rel_str)

    untracked_files.sort()
    if untracked_files:
        tar_path = bundle_dir / "untracked.tar.gz"
        with tarfile.open(tar_path, "w:gz") as tf:
            for rel_str in untracked_files:
                tf.add(wt_path / rel_str, arcname=rel_str, recursive=False)
        sha, sz = _sha256_file(tar_path)
        artifacts["untracked.tar.gz"] = {
            "sha256": sha,
            "size_bytes": sz,
            "file_count": len(untracked_files),
        }

    excluded_patterns = [".gitignore (git ls-files --others --exclude-standard)", *config.build_dir_patterns]
    manifest: dict[str, Any] = {
        "schema": SALVAGE_MANIFEST_SCHEMA,
        "source_repo": str(repo_root),
        "repo_name": repo_name,
        "source_path": str(wt_path),
        "branch": branch,
        "head_sha": head_sha,
        "default_ref": default_ref,
        "created_at": format_iso(created_at),
        "expires_at": format_iso(expires_at),
        "ttl_days": ttl_days,
        "unmerged_commit_count": unmerged_commit_count,
        "untracked_files": untracked_files,
        "excluded_patterns": excluded_patterns,
        "artifacts": artifacts,
    }

    manifest_path = bundle_dir / "manifest.json"
    tmp_manifest = bundle_dir / ".manifest.json.tmp"
    tmp_manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp_manifest, manifest_path)

    # Re-read and verify every written artifact before caller removes the worktree
    verified = verify_salvage_bundle(bundle_dir, repo_root=repo_root)
    return {
        "salvage_dir": str(bundle_dir),
        "manifest_path": str(manifest_path),
        "expires_at": verified["expires_at"],
        "artifacts": verified["artifacts"],
        "untracked_file_count": len(untracked_files),
    }
