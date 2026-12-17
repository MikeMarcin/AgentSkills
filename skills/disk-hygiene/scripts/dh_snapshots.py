"""Volume headroom, macOS APFS local snapshot context, snapshot persistence and deltas."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any
import uuid

SNAPSHOT_SCHEMA = "disk-hygiene.snapshot.v1"


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_epoch(epoch: float) -> datetime:
    """Convert a file timestamp, clamping the absurd values some tools write."""
    try:
        return datetime.fromtimestamp(epoch, timezone.utc)
    except (OverflowError, OSError, ValueError):
        return datetime.max.replace(tzinfo=timezone.utc)


def parse_iso(raw: str) -> datetime | None:
    try:
        cleaned = raw.strip()
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1] + "+00:00"
        return datetime.fromisoformat(cleaned).astimezone(timezone.utc)
    except ValueError:
        return None


def parse_duration_seconds(spec: str) -> float:
    """Parse compact duration strings like '30m', '24h', '7d' into seconds."""
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([smhdwSMHDW])\s*", spec)
    if not m:
        raise ValueError(f"Invalid duration {spec!r}; use formats like 30m, 24h, 7d.")
    amount = float(m.group(1))
    unit = m.group(2).lower()
    factors = {"s": 1.0, "m": 60.0, "h": 3600.0, "d": 86400.0, "w": 604800.0}
    return amount * factors[unit]


def _list_apfs_local_snapshots() -> dict[str, Any]:
    if sys.platform != "darwin":
        return {"supported": False, "count": 0, "snapshots": []}
    tmutil = shutil.which("tmutil")
    if not tmutil:
        return {"supported": False, "count": 0, "snapshots": [], "warning": "tmutil not found"}
    try:
        proc = subprocess.run(
            [tmutil, "listlocalsnapshots", "/"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"supported": True, "count": 0, "snapshots": [], "warning": str(exc)}
    if proc.returncode != 0:
        return {
            "supported": True,
            "count": 0,
            "snapshots": [],
            "warning": (proc.stderr or "").strip() or f"tmutil exited {proc.returncode}",
        }
    snaps = [
        line.strip()
        for line in proc.stdout.splitlines()
        if line.strip().startswith("com.apple.")
    ]
    return {"supported": True, "count": len(snaps), "snapshots": snaps}


def collect_headroom(anchor_path: Path) -> dict[str, Any]:
    probe = anchor_path
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    usage = shutil.disk_usage(probe)
    free_pct = (usage.free / usage.total * 100.0) if usage.total > 0 else 0.0
    return {
        "anchor_path": str(probe),
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
        "free_percent": round(free_pct, 2),
        "apfs_local_snapshots": _list_apfs_local_snapshots(),
    }


def build_snapshot_record(
    *,
    generated_at: datetime,
    headroom: dict[str, Any],
    root_totals: dict[str, int],
    category_totals: dict[str, int],
    worktree_summary: dict[str, int],
) -> dict[str, Any]:
    return {
        "schema": SNAPSHOT_SCHEMA,
        "generated_at": format_iso(generated_at),
        "headroom": {
            "total_bytes": headroom["total_bytes"],
            "used_bytes": headroom["used_bytes"],
            "free_bytes": headroom["free_bytes"],
            "free_percent": headroom["free_percent"],
            "apfs_local_snapshot_count": headroom["apfs_local_snapshots"]["count"],
        },
        "root_totals": dict(sorted(root_totals.items())),
        "category_totals": dict(sorted(category_totals.items())),
        "worktree_summary": dict(worktree_summary),
    }


import re as _re

_SNAPSHOT_NAME_RE = _re.compile(r"^snapshot-(\d{8}T\d{6}Z)-.+\.json$")


def _load_one_snapshot(path: Path) -> tuple[datetime, Path, dict[str, Any]] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("schema") != SNAPSHOT_SCHEMA:
        return None
    ts_raw = data.get("generated_at")
    if not isinstance(ts_raw, str):
        return None
    ts = parse_iso(ts_raw)
    if ts is None:
        return None
    return (ts, path, data)


def _chronological(item: tuple[Any, ...]) -> tuple[datetime, int, str]:
    """Order by recorded second, then by write time: quick scans can share a second."""
    path: Path = item[1]
    try:
        written = path.stat().st_mtime_ns
    except OSError:
        written = 0
    return item[0], written, path.name


def load_snapshots(snapshot_dir: Path) -> list[tuple[datetime, Path, dict[str, Any]]]:
    if not snapshot_dir.is_dir():
        return []
    records: list[tuple[datetime, Path, dict[str, Any]]] = []
    for path in sorted(snapshot_dir.glob("*.json")):
        loaded = _load_one_snapshot(path)
        if loaded is not None:
            records.append(loaded)
    records.sort(key=_chronological)
    return records


def load_relevant_snapshots(
    snapshot_dir: Path,
    generated_at: datetime,
    *,
    since_seconds: float | None = None,
) -> list[tuple[datetime, Path, dict[str, Any]]]:
    """Load only snapshots needed for delta windows by inspecting canonical filenames first."""
    if not snapshot_dir.is_dir():
        return []
    paths = sorted(snapshot_dir.glob("*.json"))
    if len(paths) <= 8:
        return load_snapshots(snapshot_dir)
    dated: list[tuple[datetime, Path]] = []
    non_canonical: list[Path] = []
    for p in paths:
        m = _SNAPSHOT_NAME_RE.match(p.name)
        if m:
            try:
                ts = datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
                dated.append((ts, p))
                continue
            except ValueError:
                pass
        non_canonical.append(p)
    if non_canonical:
        return load_snapshots(snapshot_dir)
    if not dated:
        return []
    dated.sort(key=_chronological)
    candidates: list[Path] = [dated[-1][1]]
    targets: list[tuple[datetime, float | None]] = [
        (generated_at - timedelta(hours=24), 12 * 3600.0 + 300.0),
        (generated_at - timedelta(days=7), 2 * 86400.0 + 300.0),
    ]
    if since_seconds is not None:
        targets.append((generated_at - timedelta(seconds=since_seconds), None))
    for target_dt, max_skew in targets:
        best = min(dated, key=lambda item: abs((item[0] - target_dt).total_seconds()))
        if max_skew is None or abs((best[0] - target_dt).total_seconds()) <= max_skew:
            candidates.append(best[1])
    records: list[tuple[datetime, Path, dict[str, Any]]] = []
    for p in dict.fromkeys(candidates):
        loaded = _load_one_snapshot(p)
        if loaded is not None:
            records.append(loaded)
    if not records:
        return load_snapshots(snapshot_dir)
    records.sort(key=_chronological)
    return records


def save_snapshot(snapshot_dir: Path, record: dict[str, Any], generated_at: datetime) -> Path:
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    stamp = generated_at.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = f"snapshot-{stamp}-{uuid.uuid4().hex[:8]}.json"
    dest = snapshot_dir / filename
    tmp = snapshot_dir / f".{filename}.tmp"
    tmp.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, dest)
    return dest


def _diff_snapshot(current: dict[str, Any], baseline: dict[str, Any], baseline_path: Path) -> dict[str, Any]:
    cur_roots = current.get("root_totals", {})
    base_roots = baseline.get("root_totals", {})
    root_deltas: dict[str, int] = {}
    for key in sorted(set(cur_roots) | set(base_roots)):
        root_deltas[key] = int(cur_roots.get(key, 0)) - int(base_roots.get(key, 0))

    cur_cats = current.get("category_totals", {})
    base_cats = baseline.get("category_totals", {})
    category_deltas: dict[str, int] = {}
    for key in sorted(set(cur_cats) | set(base_cats)):
        category_deltas[key] = int(cur_cats.get(key, 0)) - int(base_cats.get(key, 0))

    cur_head = current["headroom"]
    base_head = baseline["headroom"]
    top_growing_roots = [
        {"root": root, "delta_bytes": delta}
        for root, delta in sorted(root_deltas.items(), key=lambda kv: kv[1], reverse=True)
        if delta > 0
    ]
    return {
        "baseline_generated_at": baseline["generated_at"],
        "baseline_snapshot": str(baseline_path),
        "free_bytes_delta": int(cur_head["free_bytes"]) - int(base_head["free_bytes"]),
        "used_bytes_delta": int(cur_head["used_bytes"]) - int(base_head["used_bytes"]),
        "root_deltas": root_deltas,
        "category_deltas": category_deltas,
        "top_growing_roots": top_growing_roots[:5],
    }


def _closest_snapshot_to(
    prior: list[tuple[datetime, Path, dict[str, Any]]],
    target_time: datetime,
    max_skew: timedelta,
) -> tuple[datetime, Path, dict[str, Any]] | None:
    best: tuple[float, tuple[datetime, Path, dict[str, Any]]] | None = None
    for item in prior:
        skew = abs((item[0] - target_time).total_seconds())
        if skew <= max_skew.total_seconds():
            if best is None or skew < best[0]:
                best = (skew, item)
    return best[1] if best is not None else None


def compute_deltas(
    current: dict[str, Any],
    generated_at: datetime,
    prior: list[tuple[datetime, Path, dict[str, Any]]],
    *,
    since_seconds: float | None = None,
) -> dict[str, Any]:
    if not prior:
        return {
            "has_prior": False,
            "previous": None,
            "since": None,
            "window_24h": None,
            "window_7d": None,
        }

    prev_ts, prev_path, prev_data = prior[-1]
    result: dict[str, Any] = {
        "has_prior": True,
        "previous": _diff_snapshot(current, prev_data, prev_path),
        "since": None,
        "window_24h": None,
        "window_7d": None,
    }

    if since_seconds is not None:
        cutoff = generated_at - timedelta(seconds=since_seconds)
        best = min(prior, key=lambda item: abs((item[0] - cutoff).total_seconds()))
        result["since"] = _diff_snapshot(current, best[2], best[1])

    snap_24h = _closest_snapshot_to(prior, generated_at - timedelta(hours=24), timedelta(hours=12))
    if snap_24h is not None:
        result["window_24h"] = _diff_snapshot(current, snap_24h[2], snap_24h[1])

    snap_7d = _closest_snapshot_to(prior, generated_at - timedelta(days=7), timedelta(days=2))
    if snap_7d is not None:
        result["window_7d"] = _diff_snapshot(current, snap_7d[2], snap_7d[1])

    return result
