"""Offline disposable-fixture tests for fail-closed cold-archive offload and archive index (RFC-ASK-0026 AC09–AC10)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_DIR / "scripts"
CLI_SCRIPT = SCRIPTS_DIR / "disk_hygiene.py"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(Path(__file__).resolve().parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from fixture_isolation import isolate_config, isolated_env  # noqa: E402
import dh_archive  # noqa: E402
import dh_config  # noqa: E402


def _run_cli(args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None):
    full_env = isolated_env()
    if env:
        full_env.update(env)
    return subprocess.run(
        [sys.executable, "-B", str(CLI_SCRIPT), *args],
        cwd=str(cwd) if cwd else None,
        env=full_env,
        capture_output=True,
        text=True,
        check=False,
    )


def _backdate_tree(root: Path, days_ago: float = 15.0) -> None:
    old = time.time() - days_ago * 86400.0
    for dirpath, _dirnames, filenames in os.walk(root, topdown=False):
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                os.utime(p, (old, old), follow_symlinks=False)
            except (OSError, NotImplementedError):
                pass
        try:
            os.utime(dirpath, (old, old))
        except OSError:
            pass


def _write_config(path: Path, data: dict) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(isolate_config(data, path), indent=2) + "\n", encoding="utf-8")
    return path


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_executable(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def _install_mock_ssh_rsync(bin_dir: Path, *, fail_ssh: bool = False, corrupt_payload: bool = False) -> None:
    """Create portable Python mock ssh & rsync shims in bin_dir operating on local temp dirs."""
    ssh_script = f"""#!{sys.executable}
import subprocess, sys
if {fail_ssh!r}:
    sys.stderr.write("ssh: connect to host mock-nas port 22: Operation timed out\\n")
    sys.exit(255)
# Last argument is the remote shell command
remote_cmd = sys.argv[-1]
proc = subprocess.run(["/bin/sh", "-c", remote_cmd])
sys.exit(proc.returncode)
"""
    rsync_script = f"""#!{sys.executable}
import fnmatch, os, shutil, sys
from pathlib import Path

excludes = []
args = sys.argv[1:]
positional = []
i = 0
while i < len(args):
    tok = args[i]
    if tok == "--exclude" and i + 1 < len(args):
        excludes.append(args[i + 1].rstrip("/"))
        i += 2
    elif tok == "-e" and i + 1 < len(args):
        i += 2
    elif tok.startswith("-"):
        i += 1
    else:
        positional.append(tok)
        i += 1

src_raw, dst_raw = positional[0], positional[1]
dst_path = Path(dst_raw.split(":", 1)[1] if ":" in dst_raw else dst_raw)
src_path = Path(src_raw.rstrip("/"))

if src_path.is_file():
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_path, dst_path)
    sys.exit(0)

dst_path.mkdir(parents=True, exist_ok=True)
corrupted_once = False
for dirpath, dirnames, filenames in os.walk(src_path):
    rel_dir = Path(dirpath).relative_to(src_path)
    dirnames[:] = [
        d for d in dirnames
        if not any(fnmatch.fnmatch(d, pat) for pat in excludes)
    ]
    for fn in filenames:
        sfile = Path(dirpath) / fn
        dfile = dst_path / rel_dir / fn
        dfile.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(sfile, dfile)
        if {corrupt_payload!r} and not corrupted_once:
            data = bytearray(dfile.read_bytes())
            data[0] = (data[0] + 1) % 256 if data else 42
            dfile.write_bytes(bytes(data))
            corrupted_once = True
sys.exit(0)
"""
    _write_executable(bin_dir / "ssh", ssh_script)
    _write_executable(bin_dir / "rsync", rsync_script)


class TestDiskHygieneArchive(unittest.TestCase):
    def test_ac09_mounted_path_archive_strip_builds_salvage_offload_and_index_search(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            historical = root / "historical"
            salvage_root = root / "salvage"
            cold_root = root / "cold-archive"
            cold_root.mkdir(parents=True)
            index_path = root / "state" / "archive-index.jsonl"

            # 1. Staging checkout dir with regenerable build/ and node_modules/
            checkout_dir = staging / "release-checkout-2026"
            (checkout_dir / "src").mkdir(parents=True)
            (checkout_dir / "src" / "main.cpp").write_text("int main() { return 0; }\n", encoding="utf-8")
            (checkout_dir / "README.md").write_text("release notes\n", encoding="utf-8")
            (checkout_dir / "build").mkdir()
            (checkout_dir / "build" / "huge.o").write_bytes(b"B" * (128 * 1024))
            (checkout_dir / "node_modules" / "pkg").mkdir(parents=True)
            (checkout_dir / "node_modules" / "pkg" / "index.js").write_text("module.exports = 1;\n", encoding="utf-8")

            # 2. Historical art/log bundle (strip_builds default off!)
            hist_dir = historical / "render-pack-2026"
            (hist_dir / "build").mkdir(parents=True)
            (hist_dir / "art.png").write_bytes(b"\x89PNG\r\n" + b"P" * 4096)
            (hist_dir / "build" / "metadata.txt").write_text("keep historical subdir\n", encoding="utf-8")

            # 3. Active salvage bundle (has its own manifest.json — must not collide with archive manifest!)
            salv_dir = salvage_root / "20261207T120000Z-app-wt1"
            salv_dir.mkdir(parents=True)
            (salv_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema": "disk-hygiene.salvage-manifest.v1",
                        "expires_at": (datetime.now(timezone.utc) + timedelta(days=10)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                ),
                encoding="utf-8",
            )
            (salv_dir / "working-tree.patch").write_text("diff --git a/a b/a\n", encoding="utf-8")

            _backdate_tree(root, days_ago=10)
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "historical_globs": [str(historical / "*")],
                    "salvage_root": str(salvage_root),
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "mounted-path",
                        "target": str(cold_root),
                        "require_mountpoint": False,
                        "strip_builds_default": True,
                        "min_free_bytes": 1024,
                    },
                },
            )

            scan_data = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            by_path = {it["path"]: it for it in scan_data["items"]}
            id_checkout = by_path[str(checkout_dir.resolve())]["id"]
            id_hist = by_path[str(hist_dir.resolve())]["id"]

            plan_path = root / "archive-plan.json"
            p = _run_cli(
                [
                    "plan",
                    "--config",
                    str(cfg),
                    "--archive-items",
                    id_checkout,
                    id_hist,
                    "--archive-salvage",
                    "--out",
                    str(plan_path),
                    "--json",
                ]
            )
            self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
            plan_data = json.loads(p.stdout)
            self.assertEqual(len(plan_data["actions"]), 3)
            act_by_path = {a["path"]: a for a in plan_data["actions"]}
            self.assertEqual(act_by_path[str(checkout_dir.resolve())]["action"], "archive-and-remove")
            self.assertTrue(act_by_path[str(checkout_dir.resolve())]["strip_builds"])
            self.assertFalse(act_by_path[str(hist_dir.resolve())]["strip_builds"])
            self.assertFalse(act_by_path[str(salv_dir.resolve())]["strip_builds"])

            ap = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan_data["plan_hash"], "--json"]
            )
            self.assertEqual(ap.returncode, 0, msg=ap.stdout + ap.stderr)
            ap_data = json.loads(ap.stdout)
            self.assertTrue(ap_data["ok"])
            self.assertEqual(ap_data["summary"]["applied"], 3)

            # Local copies deleted only after verification
            self.assertFalse(checkout_dir.exists())
            self.assertFalse(hist_dir.exists())
            self.assertFalse(salv_dir.exists())

            # Inspect destination manifests and payloads
            res_by_orig = {r["path"]: r["archive"] for r in ap_data["results"]}

            chk_dest = Path(res_by_orig[str(checkout_dir.resolve())]["archive_uri"])
            chk_manifest = json.loads((chk_dest / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(chk_manifest["schema"], "disk-hygiene.archive-manifest.v1")
            self.assertTrue(chk_manifest["strip_builds"])
            self.assertIn("build", chk_manifest["stripped_patterns"])
            self.assertIn("node_modules", chk_manifest["stripped_patterns"])
            self.assertIn("src/main.cpp", chk_manifest["files"])
            self.assertIn("README.md", chk_manifest["files"])
            self.assertFalse(any(k.startswith("build/") or k.startswith("node_modules/") for k in chk_manifest["files"]))
            self.assertFalse((chk_dest / "payload" / "build").exists())
            self.assertEqual(
                _sha256(chk_dest / "payload" / "src" / "main.cpp"),
                chk_manifest["files"]["src/main.cpp"]["sha256"],
            )

            hist_dest = Path(res_by_orig[str(hist_dir.resolve())]["archive_uri"])
            hist_manifest = json.loads((hist_dest / "manifest.json").read_text(encoding="utf-8"))
            self.assertFalse(hist_manifest["strip_builds"])
            self.assertIn("build/metadata.txt", hist_manifest["files"])
            self.assertTrue((hist_dest / "payload" / "art.png").is_file())

            salv_dest = Path(res_by_orig[str(salv_dir.resolve())]["archive_uri"])
            self.assertTrue((salv_dest / "manifest.json").is_file())
            self.assertTrue((salv_dest / "payload" / "manifest.json").is_file())
            self.assertTrue((salv_dest / "payload" / "working-tree.patch").is_file())

            # Query archive-index.jsonl via archived --search --json and --text
            self.assertTrue(index_path.is_file())
            q_all = _run_cli(["archived", "--config", str(cfg), "--json"])
            self.assertEqual(q_all.returncode, 0, msg=q_all.stdout + q_all.stderr)
            self.assertEqual(json.loads(q_all.stdout)["count"], 3)

            q_search = _run_cli(["archived", "--config", str(cfg), "--search", "render-pack", "--json"])
            self.assertEqual(q_search.returncode, 0, msg=q_search.stdout + q_search.stderr)
            qs = json.loads(q_search.stdout)
            self.assertEqual(qs["schema"], "disk-hygiene.archived.v1")
            self.assertEqual(qs["count"], 1)
            self.assertIn("render-pack-2026", qs["entries"][0]["original_path"])
            self.assertEqual(qs["entries"][0]["backend"], "mounted-path")

            q_text = _run_cli(["archived", "--config", str(cfg), "--search", "release-checkout", "--text"])
            self.assertEqual(q_text.returncode, 0)
            self.assertIn("release-checkout-2026", q_text.stdout)

    def test_ac09_rsync_ssh_backend_end_to_end_with_mock_transport(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            remote_root = root / "mock-nas-root"
            remote_root.mkdir(parents=True)
            bin_dir = root / "mock-bin"
            _install_mock_ssh_rsync(bin_dir, fail_ssh=False, corrupt_payload=False)

            item_dir = staging / "project-bundle-1"
            (item_dir / "docs").mkdir(parents=True)
            (item_dir / "docs" / "spec.md").write_text("hello archive\n", encoding="utf-8")
            (item_dir / "build").mkdir()
            (item_dir / "build" / "temp.o").write_bytes(b"T" * 16384)
            _backdate_tree(root, days_ago=10)

            index_path = root / "state" / "archive-index.jsonl"
            cfg = _write_config(
                root / "cfg.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "rsync-ssh",
                        "target": f"mock-nas:{remote_root}",
                        "strip_builds_default": True,
                        "min_free_bytes": 1024,
                    },
                },
            )

            scan_data = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            iid = scan_data["items"][0]["id"]

            plan_path = root / "ssh-plan.json"
            p = _run_cli(["plan", "--config", str(cfg), "--archive-items", iid, "--out", str(plan_path), "--json"])
            self.assertEqual(p.returncode, 0, msg=p.stdout + p.stderr)
            plan_data = json.loads(p.stdout)

            mock_path = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
            ap = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", plan_data["plan_hash"], "--json"],
                env={"PATH": mock_path},
            )
            self.assertEqual(ap.returncode, 0, msg=ap.stdout + ap.stderr)
            ap_data = json.loads(ap.stdout)
            self.assertTrue(ap_data["ok"])
            self.assertFalse(item_dir.exists())

            arch = ap_data["results"][0]["archive"]
            self.assertEqual(arch["backend"], "rsync-ssh")
            self.assertTrue(arch["archive_uri"].startswith("ssh://mock-nas"))
            remote_dest = Path(arch["archive_uri"].removeprefix("ssh://mock-nas"))
            self.assertTrue((remote_dest / "manifest.json").is_file())
            self.assertTrue((remote_dest / "payload" / "docs" / "spec.md").is_file())
            self.assertFalse((remote_dest / "payload" / "build").exists())

            q = json.loads(_run_cli(["archived", "--config", str(cfg), "--search", "project-bundle", "--json"]).stdout)
            self.assertEqual(q["count"], 1)
            self.assertEqual(q["entries"][0]["backend"], "rsync-ssh")

    def test_ac10_fail_closed_unmounted_low_space_unreachable_and_checksum_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            source_dir = staging / "precious-drop"
            source_dir.mkdir(parents=True)
            src_file = source_dir / "important.dat"
            src_file.write_bytes(b"CRITICAL-DATA-1234567890" * 512)
            orig_sha = _sha256(src_file)
            _backdate_tree(root, days_ago=10)

            cold_root = root / "unmounted-dir"
            cold_root.mkdir(parents=True)
            index_path = root / "state" / "archive-index.jsonl"

            # 1. Negative control: require_mountpoint=True on an unmounted temp dir fails closed
            cfg_unmounted = _write_config(
                root / "cfg-unmounted.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "mounted-path",
                        "target": str(cold_root),
                        "require_mountpoint": True,
                        "min_free_bytes": 1024,
                    },
                },
            )
            iid = json.loads(_run_cli(["scan", "--config", str(cfg_unmounted), "--no-snapshot", "--json"]).stdout)["items"][0]["id"]
            p1 = root / "p-unmounted.json"
            p1_data = json.loads(
                _run_cli(["plan", "--config", str(cfg_unmounted), "--archive-items", iid, "--out", str(p1), "--json"]).stdout
            )
            a1 = _run_cli(
                ["apply", "--config", str(cfg_unmounted), "--plan", str(p1), "--approve-plan", p1_data["plan_hash"], "--json"]
            )
            self.assertEqual(a1.returncode, 1)
            r1 = json.loads(a1.stdout)
            self.assertFalse(r1["ok"])
            self.assertEqual(r1["results"][0]["status"], "failed")
            self.assertEqual(r1["results"][0]["error"]["code"], "destination_not_mounted")
            self.assertTrue(src_file.is_file())
            self.assertEqual(_sha256(src_file), orig_sha)
            self.assertFalse(index_path.exists())

            # Verify mountpoint helper accepts a genuine non-root mountpoint
            with mock.patch("os.path.ismount", side_effect=lambda p: Path(p) == cold_root.resolve()):
                self.assertTrue(dh_archive.is_mounted_nonroot_destination(cold_root))
            with mock.patch("os.path.ismount", side_effect=lambda p: Path(p) == Path(cold_root.resolve().anchor)):
                self.assertFalse(dh_archive.is_mounted_nonroot_destination(cold_root))

            # 2. Negative control: insufficient headroom fails closed
            cfg_low = _write_config(
                root / "cfg-low.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "mounted-path",
                        "target": str(cold_root),
                        "require_mountpoint": False,
                        "min_free_bytes": 10**18,
                    },
                },
            )
            p2 = root / "p-low.json"
            p2_data = json.loads(
                _run_cli(["plan", "--config", str(cfg_low), "--archive-items", iid, "--out", str(p2), "--json"]).stdout
            )
            a2 = _run_cli(
                ["apply", "--config", str(cfg_low), "--plan", str(p2), "--approve-plan", p2_data["plan_hash"], "--json"]
            )
            self.assertEqual(a2.returncode, 1)
            self.assertEqual(json.loads(a2.stdout)["results"][0]["error"]["code"], "insufficient_destination_space")
            self.assertTrue(src_file.is_file())
            self.assertEqual(_sha256(src_file), orig_sha)
            self.assertFalse(index_path.exists())

            # 3. Negative control: unreachable rsync-ssh host fails closed
            bin_unreach = root / "bin-unreach"
            _install_mock_ssh_rsync(bin_unreach, fail_ssh=True, corrupt_payload=False)
            cfg_ssh = _write_config(
                root / "cfg-ssh.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "rsync-ssh",
                        "target": f"mock-nas:{cold_root}",
                        "min_free_bytes": 1024,
                    },
                },
            )
            p3 = root / "p-ssh.json"
            p3_data = json.loads(
                _run_cli(["plan", "--config", str(cfg_ssh), "--archive-items", iid, "--out", str(p3), "--json"]).stdout
            )
            a3 = _run_cli(
                ["apply", "--config", str(cfg_ssh), "--plan", str(p3), "--approve-plan", p3_data["plan_hash"], "--json"],
                env={"PATH": f"{bin_unreach}{os.pathsep}{os.environ.get('PATH', '')}"},
            )
            self.assertEqual(a3.returncode, 1)
            self.assertEqual(json.loads(a3.stdout)["results"][0]["error"]["code"], "destination_unreachable")
            self.assertTrue(src_file.is_file())
            self.assertEqual(_sha256(src_file), orig_sha)
            self.assertFalse(index_path.exists())

            # 4. Negative control: corrupted transfer fails checksum verification via CLI (rsync-ssh)
            bin_corrupt = root / "bin-corrupt"
            _install_mock_ssh_rsync(bin_corrupt, fail_ssh=False, corrupt_payload=True)
            a4 = _run_cli(
                ["apply", "--config", str(cfg_ssh), "--plan", str(p3), "--approve-plan", p3_data["plan_hash"], "--json"],
                env={"PATH": f"{bin_corrupt}{os.pathsep}{os.environ.get('PATH', '')}"},
            )
            self.assertEqual(a4.returncode, 1)
            self.assertEqual(json.loads(a4.stdout)["results"][0]["error"]["code"], "checksum_verification_failed")
            self.assertTrue(src_file.is_file())
            self.assertEqual(_sha256(src_file), orig_sha)
            self.assertFalse(index_path.exists())

            # 5. Negative control: corrupted copy on mounted-path fails checksum verification and keeps source intact
            cfg_ok_mount = dh_config.load_config(
                _write_config(
                    root / "cfg-corrupt-mount.json",
                    {
                        "schema": "disk-hygiene.config.v1",
                        "staging_globs": [str(staging / "*")],
                        "snapshot_dir": str(root / "snaps"),
                        "archive_index_path": str(index_path),
                        "cold_archive": {
                            "backend": "mounted-path",
                            "target": str(cold_root),
                            "require_mountpoint": False,
                            "min_free_bytes": 1024,
                        },
                    },
                )
            )

            def _corrupt_dest(dest_dir: Path) -> None:
                p = dest_dir / "payload" / "important.dat"
                p.write_bytes(b"CORRUPTED" + p.read_bytes()[9:])

            with self.assertRaises(dh_archive.ArchiveError) as ctx:
                dh_archive.execute_archive_and_remove(
                    target=source_dir.resolve(),
                    category="staging-dir",
                    strip_builds=False,
                    estimated_reclaim_bytes=1024,
                    config=cfg_ok_mount,
                    _post_copy_hook=_corrupt_dest,
                )
            self.assertEqual(ctx.exception.code, "checksum_verification_failed")
            self.assertTrue(src_file.is_file())
            self.assertEqual(_sha256(src_file), orig_sha)
            self.assertFalse(index_path.exists())

    def test_ac09_ssh_tar_backend_end_to_end_with_mock_transport(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            staging = root / "staging"
            remote_root = root / "remote-nas"
            remote_root.mkdir(parents=True)
            bin_dir = root / "mock-bin"
            _install_mock_ssh_rsync(bin_dir, fail_ssh=False, corrupt_payload=False)

            item_dir = staging / "synology-dump-2026"
            (item_dir / "build").mkdir(parents=True)
            (item_dir / "notes.md").write_text("archived via ssh-tar\n", encoding="utf-8")
            (item_dir / "build" / "temp.o").write_bytes(b"O" * 8192)
            # Hostile filenames with embedded newline, backslash, and trailing space (GNU sha256sum / shasum escaping)
            hostile_nl = item_dir / "hostile-line1\nhostile-line2.txt"
            hostile_nl.write_text("newline filename payload\n", encoding="utf-8")
            hostile_bs = item_dir / "has\\backslash and trailing "
            hostile_bs.write_text("backslash and trailing space\n", encoding="utf-8")
            _backdate_tree(root, days_ago=10)

            index_path = root / "state" / "archive-index.jsonl"
            cfg = _write_config(
                root / "cfg-ssh-tar.json",
                {
                    "schema": "disk-hygiene.config.v1",
                    "staging_globs": [str(staging / "*")],
                    "snapshot_dir": str(root / "snaps"),
                    "archive_index_path": str(index_path),
                    "cold_archive": {
                        "backend": "ssh-tar",
                        "target": f"mock-nas:{remote_root}",
                        "strip_builds_default": True,
                        "min_free_bytes": 1024,
                    },
                },
            )
            scan_data = json.loads(_run_cli(["scan", "--config", str(cfg), "--no-snapshot", "--json"]).stdout)
            item_id = scan_data["items"][0]["id"]
            plan_path = root / "ssh-tar-plan.json"
            p_data = json.loads(
                _run_cli(["plan", "--config", str(cfg), "--archive-items", item_id, "--out", str(plan_path), "--json"]).stdout
            )
            ap = _run_cli(
                ["apply", "--config", str(cfg), "--plan", str(plan_path), "--approve-plan", p_data["plan_hash"], "--json"],
                env={"PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
            )
            self.assertEqual(ap.returncode, 0, msg=ap.stdout + ap.stderr)
            ap_data = json.loads(ap.stdout)
            self.assertTrue(ap_data["ok"])
            self.assertFalse(item_dir.exists())
            uri = ap_data["results"][0]["archive"]["archive_uri"]
            self.assertTrue(uri.startswith("ssh://mock-nas/"))
            dest_local = Path(uri.split("ssh://mock-nas", 1)[1])
            self.assertTrue((dest_local / "manifest.json").is_file())
            self.assertEqual((dest_local / "payload" / "notes.md").read_text(encoding="utf-8"), "archived via ssh-tar\n")
            self.assertEqual(
                (dest_local / "payload" / "hostile-line1\nhostile-line2.txt").read_text(encoding="utf-8"),
                "newline filename payload\n",
            )
            self.assertEqual(
                (dest_local / "payload" / "has\\backslash and trailing ").read_text(encoding="utf-8"),
                "backslash and trailing space\n",
            )
            self.assertFalse((dest_local / "payload" / "build").exists())


if __name__ == "__main__":
    unittest.main()
