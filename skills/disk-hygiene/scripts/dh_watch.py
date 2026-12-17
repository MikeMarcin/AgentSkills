"""Stateless threshold watch evaluation, quiet-window deduplication, and opt-in schedule rendering."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import plistlib
import shlex
import sys
from typing import Any

from dh_classify import CLASS_DURABLE
from dh_config import DiskHygieneConfig, WatchConfig
from dh_snapshots import format_iso, parse_iso, utc_now

WATCH_CHECK_SCHEMA = "disk-hygiene.watch-check.v1"
WATCH_STATE_SCHEMA = "disk-hygiene.watch-state.v1"
WATCH_ALERT_SCHEMA = "disk-hygiene.watch-alert.v1"
WATCH_SCHEDULE_SCHEMA = "disk-hygiene.watch-schedule.v1"

GIB = 1024 * 1024 * 1024


def _bytes_to_gib(value: int) -> float:
    return round(value / GIB, 3)


def load_watch_state(state_path: Path) -> dict[str, Any]:
    if not state_path.is_file():
        return {}
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def save_watch_state(state_path: Path, state: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.parent / f".{state_path.name}.tmp"
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, state_path)


def append_alert_record(alerts_log_path: Path, record: dict[str, Any]) -> None:
    alerts_log_path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    with alerts_log_path.open("a", encoding="utf-8") as fh:
        fh.write(line)


def _count_stale_worktrees(scan_payload: dict[str, Any]) -> dict[str, int]:
    missing_prunable = 0
    merged_clean_idle = 0
    live_protected = 0
    for wt in scan_payload.get("worktrees") or []:
        if wt.get("live_protected"):
            live_protected += 1
            continue
        if wt.get("missing") or wt.get("prunable"):
            missing_prunable += 1
        elif (
            not wt.get("is_main")
            and wt.get("merged_into_default") is True
            and wt.get("status_known", True)
            and int(wt.get("modified", 0)) == 0
            and int(wt.get("untracked", 0)) == 0
        ):
            merged_clean_idle += 1
    orphans = scan_payload.get("orphans") or []
    return {
        "stale_total": missing_prunable + merged_clean_idle,
        "missing_prunable": missing_prunable,
        "merged_clean_idle": merged_clean_idle,
        "unregistered_orphans": len(orphans),
        "live_protected": live_protected,
    }


def _select_growth_baseline(deltas: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    if not isinstance(deltas, dict) or not deltas.get("has_prior"):
        return None, None
    if isinstance(deltas.get("window_24h"), dict):
        return "window_24h", deltas["window_24h"]
    if isinstance(deltas.get("previous"), dict):
        return "previous", deltas["previous"]
    return None, None


def _top_durable_reclaimable(scan_payload: dict[str, Any], limit: int = 5) -> list[dict[str, Any]]:
    durable = [
        it
        for it in (scan_payload.get("items") or [])
        if it.get("classification") == CLASS_DURABLE
    ]
    durable.sort(
        key=lambda it: (-int(it.get("reclaimable_bytes", 0)), str(it.get("path", ""))),
    )
    return [
        {
            "id": it.get("id"),
            "category": it.get("category"),
            "path": it.get("path"),
            "reclaimable_bytes": int(it.get("reclaimable_bytes", 0)),
            "logical_bytes": int(it.get("logical_bytes", 0)),
            "reason_codes": list(it.get("reason_codes") or []),
        }
        for it in durable[:limit]
    ]


def _compute_alert_fingerprint(evaluated_rules: list[dict[str, Any]]) -> str | None:
    if not evaluated_rules:
        return None
    canonical: list[dict[str, Any]] = []
    for rule in sorted(evaluated_rules, key=lambda r: str(r.get("rule", ""))):
        name = str(rule.get("rule", ""))
        details = rule.get("details") or {}
        if name == "rapid_growth":
            roots = sorted(str(b.get("root", "")) for b in details.get("breaching_roots") or [])
            canonical.append({"rule": name, "roots": roots})
        else:
            canonical.append({"rule": name})
    raw = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _rule_in_quiet_window(
    rule_name: str,
    *,
    now: datetime,
    quiet_seconds: float,
    prior_state: dict[str, Any],
) -> bool:
    if quiet_seconds <= 0:
        return False
    ts_map = prior_state.get("active_rule_timestamps")
    raw_ts: str | None = None
    if isinstance(ts_map, dict) and isinstance(ts_map.get(rule_name), str):
        raw_ts = ts_map[rule_name]
    else:
        last_rules = prior_state.get("last_alert_rules")
        last_at = prior_state.get("last_alert_at")
        if isinstance(last_rules, list) and rule_name in last_rules and isinstance(last_at, str):
            raw_ts = last_at
    if raw_ts is None:
        return False
    prev_dt = parse_iso(raw_ts)
    if prev_dt is None:
        return False
    elapsed = (now - prev_dt).total_seconds()
    return 0.0 <= elapsed < quiet_seconds


def evaluate_watch_check(
    scan_payload: dict[str, Any],
    config: DiskHygieneConfig,
    *,
    now: datetime | None = None,
    ignore_quiet_window: bool = False,
) -> dict[str, Any]:
    """Evaluate headroom, rapid-growth and stale-worktree alert rules with quiet-window deduplication."""
    checked_dt = now if now is not None else (parse_iso(str(scan_payload.get("generated_at", ""))) or utc_now())
    checked_iso = format_iso(checked_dt)
    watch_cfg = config.watch

    head_raw = scan_payload.get("headroom") or {}
    free_bytes = int(head_raw.get("free_bytes", 0))
    total_bytes = int(head_raw.get("total_bytes", 0))
    free_percent = float(head_raw.get("free_percent", 0.0))
    free_gib = _bytes_to_gib(free_bytes)
    apfs_snaps = head_raw.get("apfs_local_snapshots") or {}

    headroom_summary = {
        "anchor_path": head_raw.get("anchor_path"),
        "free_bytes": free_bytes,
        "free_gib": free_gib,
        "total_bytes": total_bytes,
        "free_percent": free_percent,
        "apfs_local_snapshot_count": int(apfs_snaps.get("count", 0)),
    }

    evaluated_rules: list[dict[str, Any]] = []

    # 1. Low headroom
    min_free_bytes = int(watch_cfg.min_free_gib * GIB)
    breached_gib = free_bytes < min_free_bytes
    breached_pct = free_percent < watch_cfg.min_free_percent
    if breached_gib or breached_pct:
        reasons: list[str] = []
        if breached_gib:
            reasons.append(f"{free_gib:.2f} GiB < {watch_cfg.min_free_gib:g} GiB")
        if breached_pct:
            reasons.append(f"{free_percent:.2f}% < {watch_cfg.min_free_percent:g}%")
        evaluated_rules.append(
            {
                "rule": "low_headroom",
                "severity": "warning",
                "message": "Volume headroom below threshold: " + "; ".join(reasons),
                "details": {
                    "free_bytes": free_bytes,
                    "free_gib": free_gib,
                    "min_free_gib": watch_cfg.min_free_gib,
                    "free_percent": free_percent,
                    "min_free_percent": watch_cfg.min_free_percent,
                    "breached_gib": breached_gib,
                    "breached_percent": breached_pct,
                },
            }
        )

    # 2. Rapid growth
    deltas = scan_payload.get("deltas") or {}
    baseline_window, baseline = _select_growth_baseline(deltas)
    top_growth_deltas: list[dict[str, Any]] = []
    baseline_at: str | None = None
    if baseline is not None:
        baseline_at = baseline.get("baseline_generated_at")
        root_deltas = baseline.get("root_deltas") or {}
        positive_deltas = sorted(
            ((root, int(delta)) for root, delta in root_deltas.items() if int(delta) > 0),
            key=lambda kv: (-kv[1], kv[0]),
        )
        top_growth_deltas = [
            {"root": root, "delta_bytes": delta, "delta_gib": _bytes_to_gib(delta)}
            for root, delta in positive_deltas[:5]
        ]
        max_growth_bytes = int(watch_cfg.max_daily_growth_gib * GIB)
        breaching = [
            {"root": root, "delta_bytes": delta, "delta_gib": _bytes_to_gib(delta)}
            for root, delta in positive_deltas
            if delta > max_growth_bytes
        ]
        if breaching:
            top = breaching[0]
            evaluated_rules.append(
                {
                    "rule": "rapid_growth",
                    "severity": "warning",
                    "message": (
                        f"{len(breaching)} watched root(s) grew above {watch_cfg.max_daily_growth_gib:g} GiB "
                        f"since {baseline_window} ({top['root']}: +{top['delta_gib']:.3f} GiB)"
                    ),
                    "details": {
                        "baseline_window": baseline_window,
                        "baseline_generated_at": baseline_at,
                        "max_daily_growth_gib": watch_cfg.max_daily_growth_gib,
                        "max_daily_growth_bytes": max_growth_bytes,
                        "breaching_roots": breaching,
                    },
                }
            )

    # 3. Stale worktree clutter
    wt_clutter = _count_stale_worktrees(scan_payload)
    if wt_clutter["stale_total"] > watch_cfg.max_stale_worktrees:
        evaluated_rules.append(
            {
                "rule": "stale_worktrees",
                "severity": "warning",
                "message": (
                    f"{wt_clutter['stale_total']} stale worktrees "
                    f"(merged_clean={wt_clutter['merged_clean_idle']}, missing={wt_clutter['missing_prunable']}) "
                    f"exceeds threshold {watch_cfg.max_stale_worktrees}"
                ),
                "details": {
                    **wt_clutter,
                    "max_stale_worktrees": watch_cfg.max_stale_worktrees,
                },
            }
        )

    top_durable = _top_durable_reclaimable(scan_payload)
    fingerprint = _compute_alert_fingerprint(evaluated_rules)
    prior_state = load_watch_state(watch_cfg.state_path)
    quiet_seconds = watch_cfg.quiet_window_hours * 3600.0

    alert = False
    suppressed_by_quiet_window = False
    triggered_rules: list[dict[str, Any]] = []
    suppressed_rules: list[dict[str, Any]] = []
    alert_recorded = False

    active_rule_timestamps: dict[str, str] = {}
    if isinstance(prior_state.get("active_rule_timestamps"), dict):
        for k, v in prior_state["active_rule_timestamps"].items():
            if isinstance(k, str) and isinstance(v, str):
                active_rule_timestamps[k] = v

    next_state: dict[str, Any] = {
        "schema": WATCH_STATE_SCHEMA,
        "last_checked_at": checked_iso,
        "last_alert_at": prior_state.get("last_alert_at"),
        "last_alert_fingerprint": prior_state.get("last_alert_fingerprint"),
        "last_alert_rules": list(prior_state.get("last_alert_rules") or []),
        "active_rule_timestamps": active_rule_timestamps,
    }

    if evaluated_rules:
        if ignore_quiet_window:
            uncovered = evaluated_rules
        else:
            uncovered = [
                r
                for r in evaluated_rules
                if not _rule_in_quiet_window(
                    str(r["rule"]),
                    now=checked_dt,
                    quiet_seconds=quiet_seconds,
                    prior_state=prior_state,
                )
            ]

        if not uncovered:
            alert = False
            suppressed_by_quiet_window = True
            triggered_rules = []
            suppressed_rules = evaluated_rules
        else:
            alert = True
            suppressed_by_quiet_window = False
            triggered_rules = evaluated_rules
            suppressed_rules = []
            rule_names = sorted(str(r["rule"]) for r in evaluated_rules)
            for name in rule_names:
                active_rule_timestamps[name] = checked_iso
            next_state["last_alert_at"] = checked_iso
            next_state["last_alert_fingerprint"] = fingerprint
            next_state["last_alert_rules"] = rule_names
            next_state["active_rule_timestamps"] = active_rule_timestamps

            append_alert_record(
                watch_cfg.alerts_log_path,
                {
                    "schema": WATCH_ALERT_SCHEMA,
                    "recorded_at": checked_iso,
                    "alert_fingerprint": fingerprint,
                    "triggered_rules": rule_names,
                    "headroom": headroom_summary,
                    "worktree_clutter": wt_clutter,
                    "top_growth_deltas": top_growth_deltas,
                    "top_durable_reclaimable": top_durable,
                },
            )
            alert_recorded = True

    save_watch_state(watch_cfg.state_path, next_state)

    return {
        "ok": True,
        "schema": WATCH_CHECK_SCHEMA,
        "checked_at": checked_iso,
        "config_path": str(config.config_path),
        "snapshot_saved": scan_payload.get("snapshot_saved"),
        "state_path": str(watch_cfg.state_path),
        "alerts_log_path": str(watch_cfg.alerts_log_path),
        "alert": alert,
        "alert_recorded": alert_recorded,
        "suppressed_by_quiet_window": suppressed_by_quiet_window,
        "alert_fingerprint": fingerprint,
        "triggered_rules": triggered_rules,
        "suppressed_rules": suppressed_rules,
        "thresholds": {
            "min_free_gib": watch_cfg.min_free_gib,
            "min_free_percent": watch_cfg.min_free_percent,
            "max_daily_growth_gib": watch_cfg.max_daily_growth_gib,
            "max_stale_worktrees": watch_cfg.max_stale_worktrees,
            "quiet_window_hours": watch_cfg.quiet_window_hours,
        },
        "headroom": headroom_summary,
        "worktree_clutter": wt_clutter,
        "growth_baseline_window": baseline_window,
        "growth_baseline_at": baseline_at,
        "top_growth_deltas": top_growth_deltas,
        "top_durable_reclaimable": top_durable,
        "liveness": scan_payload.get("liveness") or {},
    }


def _cron_expression_for_interval(interval_seconds: int) -> tuple[str, str]:
    if interval_seconds % 3600 == 0:
        hours = interval_seconds // 3600
        if hours == 1:
            return "0 * * * *", "every 1h"
        if hours == 24:
            return "0 0 * * *", "every 24h"
        if 1 < hours < 24 and 24 % hours == 0:
            return f"0 */{hours} * * *", f"every {hours}h"
        clamped = max(1, min(hours, 23))
        return f"0 */{clamped} * * *", f"every ~{hours}h"
    mins = max(1, round(interval_seconds / 60))
    if mins < 60:
        return f"*/{mins} * * * *", f"every {mins}m"
    hours = max(1, min(round(mins / 60), 23))
    return f"0 */{hours} * * *", f"every ~{hours}h"


def render_schedule(
    kind: str,
    *,
    script_path: Path,
    config_path: Path,
    watch_cfg: WatchConfig,
    interval_seconds: int | None = None,
    python_executable: str | None = None,
) -> dict[str, Any]:
    """Render an opt-in non-daemon schedule template without modifying OS scheduler directories."""
    eff_interval = int(interval_seconds) if interval_seconds is not None else int(watch_cfg.interval_seconds)
    if eff_interval < 1:
        raise ValueError("interval_seconds must be a positive integer.")

    py_exe = python_executable or sys.executable
    resolved_script = script_path.resolve()
    log_dir = watch_cfg.state_path.parent

    if kind == "launchd":
        plist_obj: dict[str, Any] = {
            "Label": watch_cfg.launchd_label,
            "ProgramArguments": [
                py_exe,
                "-B",
                str(resolved_script),
                "--config",
                str(config_path),
                "watch",
                "--check",
                "--json",
            ],
            "StartInterval": eff_interval,
            "RunAtLoad": False,
            "ProcessType": "Background",
            "StandardOutPath": str(log_dir / "watch-stdout.log"),
            "StandardErrorPath": str(log_dir / "watch-stderr.log"),
        }
        rendered = plistlib.dumps(plist_obj, fmt=plistlib.FMT_XML, sort_keys=True).decode("utf-8")
        return {
            "ok": True,
            "schema": WATCH_SCHEDULE_SCHEMA,
            "format": "launchd",
            "interval_seconds": eff_interval,
            "written": False,
            "install_hint": (
                f"Save to ~/Library/LaunchAgents/{watch_cfg.launchd_label}.plist "
                f"and load with: launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/{watch_cfg.launchd_label}.plist"
            ),
            "plist": plist_obj,
            "rendered": rendered,
        }

    cmd_parts = [
        shlex.quote(py_exe),
        "-B",
        shlex.quote(str(resolved_script)),
        "--config",
        shlex.quote(str(config_path)),
        "watch",
        "--check",
        "--json",
    ]
    cmd_str = " ".join(cmd_parts)

    if kind == "cron":
        cron_expr, label_desc = _cron_expression_for_interval(eff_interval)
        log_file = shlex.quote(str(log_dir / "watch-cron.log"))
        rendered = (
            f"# Opt-in disk-hygiene periodic check ({label_desc}; uncomment to install via `crontab -e`)\n"
            f"# {cron_expr} {cmd_str} >> {log_file} 2>&1\n"
        )
        return {
            "ok": True,
            "schema": WATCH_SCHEDULE_SCHEMA,
            "format": "cron",
            "interval_seconds": eff_interval,
            "cron_expression": cron_expr,
            "written": False,
            "install_hint": "Paste and uncomment into your user crontab with: crontab -e",
            "rendered": rendered,
        }

    if kind == "prompt":
        hours_str = (
            f"{eff_interval // 3600}h"
            if eff_interval % 3600 == 0
            else f"{max(1, round(eff_interval / 60))}m"
        )
        rendered = (
            f"/schedule every {hours_str}: Run `{cmd_str}` (read-only against watched workspaces). "
            "If `alert` is false, stay quiet. If `alert` is true, report `triggered_rules`, "
            "`headroom`, `top_growth_deltas`, and `top_durable_reclaimable`, and offer a `plan` "
            "preview without deleting any files until the user approves `plan_hash`.\n"
        )
        return {
            "ok": True,
            "schema": WATCH_SCHEDULE_SCHEMA,
            "format": "prompt",
            "interval_seconds": eff_interval,
            "written": False,
            "install_hint": "Use in your agent session scheduler without installing any OS background daemon.",
            "rendered": rendered,
        }

    raise ValueError(f"Unsupported schedule format {kind!r}; expected 'launchd', 'cron', or 'prompt'.")
