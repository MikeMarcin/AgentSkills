#!/usr/bin/env python3
"""Deterministic APFS-aware disk-hygiene diagnosis, guarded plan/apply, salvage, archive, and watch CLI."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any

# Resolve sibling modules relative to the installed skill script (works through symlinks)
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from dh_apfs import measure_path
from dh_apply import ApplyError, execute_plan, load_and_verify_plan
from dh_archive import query_archive_index
from dh_classify import (
    CLASS_CACHE,
    CLASS_DURABLE,
    CLASS_LIVE,
    CLASS_TRIAGE,
    classify_all,
)
from dh_config import (
    ConfigError,
    DiskHygieneConfig,
    WatchConfig,
    load_config,
    resolve_config_path,
    starter_config_template,
)
from dh_liveness import collect_liveness
from dh_plan import PlanRefusalError, build_plan
from dh_snapshots import (
    build_snapshot_record,
    collect_headroom,
    compute_deltas,
    format_iso,
    load_relevant_snapshots,
    parse_duration_seconds,
    save_snapshot,
    utc_now,
)
from dh_watch import evaluate_watch_check, render_schedule
from dh_worktrees import collect_worktrees_and_orphans

SCAN_SCHEMA = "disk-hygiene.scan.v1"
WORKTREES_SCHEMA = "disk-hygiene.worktrees.v1"
INIT_SCHEMA = "disk-hygiene.init-config.v1"


def _fmt_bytes(num: int) -> str:
    sign = "-" if num < 0 else ""
    val = float(abs(num))
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if val < 1024.0 or unit == "TiB":
            return f"{sign}{val:.1f} {unit}" if unit != "B" else f"{sign}{int(val)} B"
        val /= 1024.0
    return f"{sign}{int(val)} B"


def _emit_json(payload: dict[str, Any], *, compact: bool = False) -> None:
    if compact:
        print(json.dumps(payload, separators=(",", ":"), sort_keys=False))
    else:
        print(json.dumps(payload, indent=2, sort_keys=False))


def _cmd_init_config(args: argparse.Namespace) -> int:
    template = starter_config_template()
    target = resolve_config_path(args.write) if args.write else resolve_config_path(args.config)
    if args.write and not args.dry_run:
        if target.exists() and not args.overwrite:
            err = ConfigError(
                "config_exists",
                f"Config file already exists at {target}; pass --overwrite to replace it.",
                config_path=target,
            )
            _emit_json(err.to_dict())
            return 2
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.parent / f".{target.name}.tmp"
        tmp.write_text(json.dumps(template, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, target)
        payload = {
            "ok": True,
            "schema": INIT_SCHEMA,
            "written": True,
            "config_path": str(target.resolve()),
            "template": template,
        }
    else:
        payload = {
            "ok": True,
            "schema": INIT_SCHEMA,
            "written": False,
            "dry_run": True,
            "config_path": str(target),
            "template": template,
        }
    if args.text:
        print(json.dumps(template, indent=2))
    else:
        _emit_json(payload)
    return 0


def _collect_root_totals(config: DiskHygieneConfig) -> dict[str, int]:
    totals: dict[str, int] = {}
    for root in config.watched_roots():
        if root.exists():
            totals[str(root)] = measure_path(root).reclaimable_bytes
        else:
            totals[str(root)] = 0
    return totals


def _summarize_worktrees(inventories: list[Any], orphans: list[Any]) -> dict[str, int]:
    total = 0
    missing = 0
    merged_clean = 0
    dirty_or_unmerged = 0
    locked = 0
    live = 0
    for repo in inventories:
        for wt in repo.worktrees:
            total += 1
            if wt.locked:
                locked += 1
            if wt.live_protected:
                live += 1
            if wt.missing or wt.prunable:
                missing += 1
            elif not wt.is_main:
                if wt.merged_into_default is True and wt.modified == 0 and wt.untracked == 0:
                    merged_clean += 1
                else:
                    dirty_or_unmerged += 1
    return {
        "registered_total": total,
        "missing_prunable": missing,
        "merged_clean_idle": merged_clean,
        "dirty_or_unmerged": dirty_or_unmerged,
        "locked": locked,
        "live_protected": live,
        "unregistered_orphans": len(orphans),
    }


def _render_worktrees_text(payload: dict[str, Any]) -> str:
    lines = ["Worktree inventory (size-independent):"]
    rows = payload["worktrees"]
    if not rows:
        lines.append("  (no registered Git worktrees found under configured repo_roots)")
    for wt in rows:
        flags: list[str] = []
        if wt["is_main"]:
            flags.append("MAIN")
        if wt["missing"] or wt["prunable"]:
            flags.append("MISSING")
        elif wt["merged_into_default"] is True and wt["modified"] == 0 and wt["untracked"] == 0:
            flags.append("MERGED,CLEAN")
        else:
            if wt["merged_into_default"] is False:
                flags.append("UNMERGED")
            if wt["modified"] or wt["untracked"]:
                flags.append(f"DIRTY({wt['modified']}m,{wt['untracked']}u)")
        if wt["locked"]:
            flags.append("LOCKED")
        if wt["live_protected"]:
            flags.append("LIVE")
        flag_str = ",".join(flags) or "OK"
        branch = wt["branch"] or ("detached" if wt["detached"] else "-")
        lines.append(
            f"  [{flag_str}] {wt['repo']} ({branch}) "
            f"logical={_fmt_bytes(wt['logical_bytes'])} reclaim={_fmt_bytes(wt['reclaimable_bytes'])} "
            f"{wt['path']}"
        )
    if payload["orphans"]:
        lines.append("Unregistered orphan worktree directories:")
        for orph in payload["orphans"]:
            tag = "LIVE" if orph["live_protected"] else "ORPHAN"
            lines.append(
                f"  [{tag}] reclaim={_fmt_bytes(orph['reclaimable_bytes'])} {orph['path']}"
            )
    return "\n".join(lines)


def _render_scan_text(payload: dict[str, Any]) -> str:
    head = payload["headroom"]
    lines = [
        f"Disk Hygiene Scan ({payload['generated_at']})",
        f"Headroom: {_fmt_bytes(head['free_bytes'])} free / {_fmt_bytes(head['total_bytes'])} total "
        f"({head['free_percent']}% free), APFS local snapshots: {head['apfs_local_snapshots']['count']}",
    ]
    deltas = payload["deltas"]
    if deltas["has_prior"] and deltas["previous"] is not None:
        prev = deltas["previous"]
        lines.append(f"Delta vs previous snapshot ({prev['baseline_generated_at']}):")
        for entry in prev["top_growing_roots"]:
            lines.append(f"  +{_fmt_bytes(entry['delta_bytes'])}  {entry['root']}")
    lines.append(_render_worktrees_text({"worktrees": payload["worktrees"], "orphans": payload["orphans"]}))
    durable = [it for it in payload["items"] if it["classification"] == CLASS_DURABLE]
    lines.append(f"Durable reclaimable items ({len(durable)}):")
    for it in durable[:15]:
        lines.append(
            f"  {_fmt_bytes(it['reclaimable_bytes']):>10}  [{it['category']}] {','.join(it['reason_codes'])}  {it['path']}"
        )
    caches = [it for it in payload["items"] if it["classification"] == CLASS_CACHE]
    if caches:
        lines.append(f"Bounded caches ({len(caches)} — never wipe during normal prune):")
        for it in caches:
            advice = it.get("details", {}).get("cap_advice") or "within budget"
            lines.append(f"  {_fmt_bytes(it['logical_bytes']):>10}  {it['path']}  ({advice})")
    if payload["structural_findings"]:
        lines.append(f"Structural findings ({len(payload['structural_findings'])}):")
        for f in payload["structural_findings"]:
            lines.append(
                f"  [{f['kind']}] {f['repo']} {f.get('pattern', f.get('rel_path', ''))}: "
                f"{f['recommendation']}"
            )
    return "\n".join(lines)


def _cmd_worktrees(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    liveness = collect_liveness()
    inventories, orphans = collect_worktrees_and_orphans(config, liveness)
    flat_worktrees = [wt.to_dict() for repo in inventories for wt in repo.worktrees]
    payload = {
        "ok": True,
        "schema": WORKTREES_SCHEMA,
        "generated_at": format_iso(utc_now()),
        "config_path": str(config.config_path),
        "include_small": True,
        "liveness": liveness.to_summary(),
        "summary": _summarize_worktrees(inventories, orphans),
        "worktrees": flat_worktrees,
        "orphans": [o.to_dict() for o in orphans],
    }
    if args.text:
        print(_render_worktrees_text(payload))
    else:
        _emit_json(payload)
    return 0


def _run_scan_payload(
    config: DiskHygieneConfig,
    *,
    no_snapshot: bool,
    since_seconds: float | None = None,
) -> dict[str, Any]:
    generated_at = utc_now()
    liveness = collect_liveness(now_epoch=generated_at.timestamp())
    inventories, orphans = collect_worktrees_and_orphans(config, liveness)
    items, structural_findings = classify_all(inventories, orphans, config, liveness)

    anchor = config.repo_roots[0] if config.repo_roots else config.config_path.parent
    headroom = collect_headroom(anchor)
    root_totals = _collect_root_totals(config)
    wt_summary = _summarize_worktrees(inventories, orphans)

    category_totals: dict[str, int] = {
        CLASS_DURABLE: 0,
        CLASS_TRIAGE: 0,
        CLASS_CACHE: 0,
        CLASS_LIVE: 0,
    }
    for it in items:
        cls = it["classification"]
        if cls in category_totals:
            category_totals[cls] += int(it["reclaimable_bytes"])

    prior_snapshots = load_relevant_snapshots(config.snapshot_dir, generated_at, since_seconds=since_seconds)
    snapshot_record = build_snapshot_record(
        generated_at=generated_at,
        headroom=headroom,
        root_totals=root_totals,
        category_totals=category_totals,
        worktree_summary=wt_summary,
    )
    deltas = compute_deltas(snapshot_record, generated_at, prior_snapshots, since_seconds=since_seconds)

    saved_snapshot_path: str | None = None
    if not no_snapshot:
        saved_snapshot_path = str(save_snapshot(config.snapshot_dir, snapshot_record, generated_at))

    sizing_modes = sorted({wt.size.sizing_mode for repo in inventories for wt in repo.worktrees if not wt.missing})
    if not sizing_modes:
        sizing_modes = [measure_path(anchor).sizing_mode] if anchor.exists() else ["posix-blocks"]

    return {
        "ok": True,
        "schema": SCAN_SCHEMA,
        "generated_at": format_iso(generated_at),
        "config_path": str(config.config_path),
        "sizing_mode": sizing_modes[0],
        "headroom": headroom,
        "liveness": liveness.to_summary(),
        "root_totals": root_totals,
        "category_totals": category_totals,
        "deltas": deltas,
        "snapshot_saved": saved_snapshot_path,
        "worktree_summary": wt_summary,
        "worktrees": [wt.to_dict() for repo in inventories for wt in repo.worktrees],
        "orphans": [o.to_dict() for o in orphans],
        "items": items,
        "structural_findings": structural_findings,
    }


def _run_plan_inventory(config: DiskHygieneConfig) -> dict[str, Any]:
    """Lightweight live inventory for `plan` without --from-scan; skips headroom/root totals/snapshots."""
    generated_at = utc_now()
    liveness = collect_liveness(now_epoch=generated_at.timestamp())
    inventories, orphans = collect_worktrees_and_orphans(config, liveness)
    items, _ = classify_all(inventories, orphans, config, liveness)
    premeasured: dict[str, Any] = {}
    for repo in inventories:
        for wt in repo.worktrees:
            if not wt.missing and not wt.bare:
                premeasured[str(wt.path)] = wt.size
            for bd in wt.build_dirs:
                premeasured[str(bd.path)] = bd.size
    for orphan in orphans:
        premeasured[str(orphan.path)] = orphan.size
    sizing_modes = sorted({wt.size.sizing_mode for repo in inventories for wt in repo.worktrees if not wt.missing})
    return {
        "ok": True,
        "schema": SCAN_SCHEMA,
        "generated_at": format_iso(generated_at),
        "config_path": str(config.config_path),
        "sizing_mode": sizing_modes[0] if sizing_modes else "posix-blocks",
        "items": items,
        "_premeasured_sizes": premeasured,
    }


def _cmd_scan(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    since_seconds: float | None = None
    if args.since:
        try:
            since_seconds = parse_duration_seconds(args.since)
        except ValueError as exc:
            _emit_json(ConfigError("invalid_argument", str(exc)).to_dict())
            return 2

    payload = _run_scan_payload(config, no_snapshot=bool(args.no_snapshot), since_seconds=since_seconds)
    if getattr(args, "out", None) is not None:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = out_path.parent / f".{out_path.name}.tmp"
        tmp_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
        os.replace(tmp_path, out_path)
        payload["scan_path"] = str(out_path.resolve())
    if args.text:
        print(_render_scan_text(payload))
    else:
        _emit_json(payload, compact=bool(getattr(args, "compact", False)))
    return 0


def _render_plan_text(plan: dict[str, Any]) -> str:
    lines = [
        f"Disk Hygiene Plan ({plan['generated_at']})",
        f"plan_hash: {plan['plan_hash']}",
        f"Estimated reclaim: {_fmt_bytes(plan['estimated_reclaim_bytes'])} "
        f"(logical={_fmt_bytes(plan['estimated_logical_bytes'])}, "
        f"private={_fmt_bytes(plan['estimated_private_bytes'])}, "
        f"shared_external={_fmt_bytes(plan['estimated_shared_clone_bytes'])})",
    ]
    for warn in plan.get("warnings") or []:
        lines.append(f"WARNING: {warn}")
    lines.append(f"Actions ({len(plan['actions'])}):")
    for act in plan["actions"]:
        lines.append(
            f"  [{act['action_id']}] {act['action']:28} "
            f"{_fmt_bytes(act['estimated_bytes']['reclaimable_bytes']):>10}  {act['path']}"
        )
    return "\n".join(lines)


def _render_apply_text(result: dict[str, Any]) -> str:
    s = result["summary"]
    lines = [
        f"Disk Hygiene Apply ({result['applied_at']}) plan_hash={result['plan_hash']}",
        f"Summary: applied={s['applied']} blocked={s['blocked']} failed={s['failed']} "
        f"estimated_reclaim={_fmt_bytes(s['estimated_reclaim_bytes'])}",
    ]
    for row in result["results"]:
        extra = ""
        if row["status"] == "blocked":
            extra = f" ({', '.join(row.get('blocking_preconditions') or [])})"
        elif row["status"] == "failed":
            extra = f" ({(row.get('error') or {}).get('message', '')})"
        lines.append(f"  [{row['action_id']}] {row['status']:8} {row['action']:28} {row['path']}{extra}")
    return "\n".join(lines)


def _cmd_plan(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    if args.from_scan is not None:
        scan_path = Path(args.from_scan)
        if not scan_path.is_file():
            raise PlanRefusalError("scan_not_found", f"Scan file not found: {scan_path}")
        try:
            scan_payload = json.loads(scan_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise PlanRefusalError("invalid_scan", f"Failed to parse scan JSON at {scan_path}: {exc}") from exc
        if not isinstance(scan_payload, dict) or scan_payload.get("schema") != SCAN_SCHEMA:
            raise PlanRefusalError("invalid_scan", f"Expected scan schema {SCAN_SCHEMA!r} in {scan_path}.")
    else:
        scan_payload = _run_plan_inventory(config)

    strip_opt: bool | None = None
    if getattr(args, "strip_builds", False):
        strip_opt = True
    elif getattr(args, "no_strip_builds", False):
        strip_opt = False

    plan = build_plan(
        scan_payload=scan_payload,
        config=config,
        item_ids=args.items,
        tier=args.tier,
        worktrees_only=bool(args.worktrees_only),
        expired_salvage=bool(args.expired_salvage),
        archive_salvage=bool(args.archive_salvage),
        salvage_worktrees=args.salvage_worktrees,
        allow_dirty=args.allow_dirty,
        archive_items=getattr(args, "archive_items", None),
        delete_merged_branches=bool(args.delete_merged_branches),
        strip_builds=strip_opt,
    )

    if args.out is not None:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = out_path.parent / f".{out_path.name}.tmp"
        tmp_path.write_text(json.dumps(plan, indent=2, sort_keys=False) + "\n", encoding="utf-8")
        os.replace(tmp_path, out_path)
        plan["plan_path"] = str(out_path.resolve())

    if args.text:
        print(_render_plan_text(plan))
    else:
        _emit_json(plan)
    return 0


def _cmd_apply(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    plan_data = load_and_verify_plan(args.plan, args.approve_plan)
    result = execute_plan(plan_data=plan_data, config=config)
    if args.text:
        print(_render_apply_text(result))
    else:
        _emit_json(result)
    return 0 if result["ok"] else 1


def _render_archived_text(payload: dict[str, Any]) -> str:
    header = f"Cold-archive index ({payload['count']} entries"
    if payload.get("query"):
        header += f", search={payload['query']!r}"
    header += f"): {payload['archive_index_path']}"
    lines = [header]
    for entry in payload["entries"]:
        lines.append(
            f"  {entry.get('archived_at', '-')}  [{entry.get('backend', '-')}] "
            f"{_fmt_bytes(int(entry.get('bytes_freed', 0))):>10}  "
            f"{entry.get('original_path', '-')} -> {entry.get('archive_uri', '-')}"
        )
    return "\n".join(lines)


def _cmd_archived(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    payload = query_archive_index(config.archive_index_path, search=args.search, limit=args.limit)
    if args.text:
        print(_render_archived_text(payload))
    else:
        _emit_json(payload)
    return 0


def _render_watch_text(payload: dict[str, Any]) -> str:
    head = payload["headroom"]
    wt = payload["worktree_clutter"]
    if payload["alert"]:
        status = "ALERT"
    elif payload["suppressed_by_quiet_window"]:
        status = "SUPPRESSED (quiet window)"
    else:
        status = "HEALTHY"
    lines = [
        f"Disk Hygiene Watch ({payload['checked_at']}): {status}",
        f"Headroom: {_fmt_bytes(head['free_bytes'])} free / {_fmt_bytes(head['total_bytes'])} total "
        f"({head['free_percent']}% free), stale worktrees: {wt['stale_total']} "
        f"(merged_clean={wt['merged_clean_idle']}, missing={wt['missing_prunable']})",
    ]
    if payload["triggered_rules"]:
        lines.append(f"Triggered rules ({len(payload['triggered_rules'])}):")
        for rule in payload["triggered_rules"]:
            lines.append(f"  [{rule['rule']}] {rule['message']}")
    if payload["suppressed_rules"]:
        lines.append(f"Suppressed rules ({len(payload['suppressed_rules'])}):")
        for rule in payload["suppressed_rules"]:
            lines.append(f"  [{rule['rule']}] {rule['message']}")
    if payload["top_growth_deltas"]:
        lines.append("Top growth deltas:")
        for entry in payload["top_growth_deltas"]:
            lines.append(f"  +{_fmt_bytes(entry['delta_bytes']):>10}  {entry['root']}")
    if payload["top_durable_reclaimable"]:
        lines.append("Top durable reclaimable:")
        for it in payload["top_durable_reclaimable"]:
            lines.append(
                f"  {_fmt_bytes(it['reclaimable_bytes']):>10}  [{it['category']}] {it['path']}"
            )
    return "\n".join(lines)


def _cmd_watch(args: argparse.Namespace) -> int:
    if args.render_schedule is not None:
        if args.interval_seconds is not None and args.interval_seconds < 1:
            raise ConfigError("invalid_argument", "--interval-seconds must be a positive integer.")
        cfg_path = resolve_config_path(args.config)
        if cfg_path.exists():
            config = load_config(cfg_path)
            watch_cfg = config.watch
            effective_cfg_path = config.config_path
        else:
            watch_cfg = WatchConfig()
            effective_cfg_path = cfg_path
        rendered = render_schedule(
            args.render_schedule,
            script_path=Path(__file__).resolve(),
            config_path=effective_cfg_path,
            watch_cfg=watch_cfg,
            interval_seconds=args.interval_seconds,
        )
        if args.json:
            _emit_json(rendered)
        else:
            sys.stdout.write(rendered["rendered"])
        return 0

    config = load_config(args.config)
    scan_payload = _run_scan_payload(config, no_snapshot=False)
    result = evaluate_watch_check(
        scan_payload,
        config,
        ignore_quiet_window=bool(args.ignore_quiet_window),
    )
    if args.text:
        print(_render_watch_text(result))
    else:
        _emit_json(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="disk_hygiene.py",
        description="APFS-clone-aware, liveness-protected disk-hygiene diagnosis and guarded pruning CLI.",
    )
    parser.add_argument("--config", type=Path, default=None, help="Path to personal disk-hygiene config JSON.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-config", help="Render or write a starter personal config template.")
    p_init.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_init.add_argument("--dry-run", action="store_true", help="Print template without writing to disk.")
    p_init.add_argument("--write", type=Path, default=None, help="Destination path to write starter config.")
    p_init.add_argument("--overwrite", action="store_true", help="Overwrite an existing config file.")
    p_init.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_init.add_argument("--text", action="store_true", help="Emit raw template JSON text.")

    p_scan = sub.add_parser("scan", help="Run read-only APFS-aware, liveness-protected inventory scan.")
    p_scan.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_scan.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_scan.add_argument("--text", action="store_true", help="Emit concise human-readable report.")
    p_scan.add_argument("--save-snapshot", action="store_true", default=True, help="Save snapshot (default).")
    p_scan.add_argument("--no-snapshot", action="store_true", help="Skip writing a snapshot.")
    p_scan.add_argument("--since", type=str, default=None, help="Compute delta against snapshot near DURATION ago (e.g. 24h, 7d).")
    p_scan.add_argument("--out", type=Path, default=None, help="Write canonical scan JSON atomically to PATH for reuse with plan --from-scan.")
    p_scan.add_argument("--compact", action="store_true", help="Emit single-line compact JSON to stdout.")

    p_wt = sub.add_parser("worktrees", help="List every registered Git worktree (any size) and orphan directories.")
    p_wt.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_wt.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_wt.add_argument("--text", action="store_true", help="Emit concise human-readable table.")
    p_wt.add_argument(
        "--include-small",
        action="store_true",
        default=True,
        help="Include tiny and 0-byte worktrees (always on by default).",
    )

    p_plan = sub.add_parser("plan", help="Preview a deterministic hash-locked prune, declutter, salvage, or archive plan.")
    p_plan.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_plan.add_argument("--from-scan", type=Path, default=None, help="Use a previously saved scan --json file.")
    p_plan.add_argument("--items", nargs="+", action="extend", default=[], help="Explicit scan item IDs to plan.")
    p_plan.add_argument("--tier", type=str, default=None, help="Select tier (supported: safe-durable).")
    p_plan.add_argument("--worktrees-only", action="store_true", help="Select durable-reclaimable worktrees and orphans.")
    p_plan.add_argument("--expired-salvage", action="store_true", help="Select expired salvage bundles.")
    p_plan.add_argument(
        "--archive-salvage",
        action="store_true",
        help="Offload non-live salvage bundles to configured cold_archive via archive-and-remove.",
    )
    p_plan.add_argument(
        "--salvage-worktrees",
        nargs="+",
        action="extend",
        default=[],
        help="Dirty or unmerged worktree item IDs to salvage before removing.",
    )
    p_plan.add_argument(
        "--allow-dirty",
        nargs="+",
        action="extend",
        default=[],
        help="Explicit per-item override for git-worktree-remove --force on dirty/unmerged worktrees.",
    )
    p_plan.add_argument(
        "--delete-merged-branches",
        action="store_true",
        help="Opt-in safe 'git branch -d' (merged-only) after removing clean merged worktrees.",
    )
    p_plan.add_argument(
        "--archive-items",
        nargs="+",
        action="extend",
        default=[],
        help="Explicit item IDs to offload via cold-archive archive-and-remove.",
    )
    p_plan.add_argument("--strip-builds", action="store_true", help="Exclude regenerable build dirs during cold-archive offload.")
    p_plan.add_argument("--no-strip-builds", action="store_true", help="Include build dirs during cold-archive offload.")
    p_plan.add_argument("--out", type=Path, default=None, help="Write canonical plan JSON atomically to PATH.")
    p_plan.add_argument("--dry-run", action="store_true", help="Explicit preview flag (plan never mutates workspaces).")
    p_plan.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_plan.add_argument("--text", action="store_true", help="Emit concise human-readable plan preview.")

    p_apply = sub.add_parser("apply", help="Execute a hash-approved plan with fail-closed precondition re-checks.")
    p_apply.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_apply.add_argument("--plan", type=Path, required=True, help="Path to plan JSON generated by 'plan --out'.")
    p_apply.add_argument("--approve-plan", type=str, default=None, help="Canonical plan_hash approving execution.")
    p_apply.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_apply.add_argument("--text", action="store_true", help="Emit concise human-readable apply report.")

    p_arch = sub.add_parser("archived", help="Search the local cold-archive ledger (archive-index.jsonl).")
    p_arch.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_arch.add_argument("--search", type=str, default=None, help="Case-insensitive substring search filter.")
    p_arch.add_argument("--limit", type=int, default=None, help="Maximum number of most-recent entries to return.")
    p_arch.add_argument("--json", action="store_true", default=True, help="Emit structured JSON (default).")
    p_arch.add_argument("--text", action="store_true", help="Emit concise human-readable ledger table.")

    p_watch = sub.add_parser(
        "watch",
        help="Run a stateless threshold check or render opt-in non-daemon schedule templates.",
    )
    p_watch.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    watch_mode = p_watch.add_mutually_exclusive_group(required=True)
    watch_mode.add_argument(
        "--check",
        action="store_true",
        help="Run a read-only scan, save one snapshot, and evaluate alert thresholds.",
    )
    watch_mode.add_argument(
        "--render-schedule",
        choices=("launchd", "cron", "prompt"),
        default=None,
        help="Render an opt-in non-daemon schedule template to stdout without modifying OS schedulers.",
    )
    p_watch.add_argument(
        "--ignore-quiet-window",
        action="store_true",
        help="Emit alerts even if matching rules were already alerted within quiet_window_hours.",
    )
    p_watch.add_argument(
        "--interval-seconds",
        type=int,
        default=None,
        help="Optional schedule interval override in seconds for --render-schedule.",
    )
    p_watch.add_argument("--json", action="store_true", default=False, help="Emit structured JSON.")
    p_watch.add_argument("--text", action="store_true", help="Emit concise human-readable watch summary.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "init-config":
            return _cmd_init_config(args)
        if args.command == "worktrees":
            return _cmd_worktrees(args)
        if args.command == "scan":
            return _cmd_scan(args)
        if args.command == "plan":
            return _cmd_plan(args)
        if args.command == "apply":
            return _cmd_apply(args)
        if args.command == "archived":
            return _cmd_archived(args)
        if args.command == "watch":
            return _cmd_watch(args)
        parser.error(f"Unknown command: {args.command}")
    except (ConfigError, PlanRefusalError, ApplyError) as exc:
        _emit_json(exc.to_dict())
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
