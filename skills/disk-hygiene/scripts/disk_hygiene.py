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

from dh_apply import ApplyError, execute_plan, load_and_verify_plan
from dh_archive import query_archive_index
from dh_classify import CLASS_CACHE, CLASS_DURABLE, CLASS_LIVE
from dh_config import (
    ConfigError,
    WatchConfig,
    load_config,
    resolve_config_path,
    starter_config_template,
)
from dh_inventory import (
    collect_inventory,
    load_scan,
    refresh_for_plan,
    run_scan,
    run_scoped_scan,
    summarize_worktrees,
)
from dh_plan import PlanRefusalError, build_plan
from dh_report import DEFAULT_LIMIT, fmt_bytes as _fmt_bytes, render_scan_text, render_worktrees_text
from dh_snapshots import format_iso, parse_duration_seconds
from dh_watch import evaluate_watch_check, render_schedule

WORKTREES_SCHEMA = "disk-hygiene.worktrees.v1"
INIT_SCHEMA = "disk-hygiene.init-config.v1"
LIMIT_HELP = "Items to list per text section (0 for all)."


def expand_ids(values: list[str] | None) -> list[str]:
    """Accept IDs as separate arguments, comma/whitespace/newline separated, or as @FILE."""
    ids: list[str] = []
    for value in values or []:
        text = value
        if value.startswith("@"):
            try:
                lines = Path(value[1:]).expanduser().read_text(encoding="utf-8").splitlines()
            except (OSError, UnicodeDecodeError) as exc:
                raise PlanRefusalError("invalid_argument", f"Cannot read item IDs from {value[1:]}: {exc}") from exc
            text = " ".join(line.split("#", 1)[0] for line in lines)
        ids.extend(text.replace(",", " ").split())
    return list(dict.fromkeys(ids))


def _write_json_atomically(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp"
    tmp_path.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n", encoding="utf-8")
    os.replace(tmp_path, path)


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


def _cmd_worktrees(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    inventory = collect_inventory(config, classify=False)
    payload = {
        "ok": True,
        "schema": WORKTREES_SCHEMA,
        "generated_at": format_iso(inventory.generated_at),
        "config_path": str(config.config_path),
        "include_small": True,
        "liveness": inventory.liveness.to_summary(),
        "summary": summarize_worktrees(inventory.worktrees, inventory.orphans),
        "worktrees": inventory.worktrees,
        "orphans": inventory.orphans,
        "unverified_worktree_dirs": inventory.unverified_worktree_dirs,
    }
    if args.text:
        print(render_worktrees_text(payload))
    else:
        _emit_json(payload)
    return 0


def _cmd_scan(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    since_seconds: float | None = None
    if args.since:
        try:
            since_seconds = parse_duration_seconds(args.since)
        except ValueError as exc:
            raise ConfigError("invalid_argument", str(exc)) from exc

    item_ids = expand_ids(args.items)
    if args.paths or item_ids:
        if item_ids and args.from_scan is None:
            raise ConfigError("invalid_argument", "scan --items needs --from-scan SCAN.json; use --paths without one.")
        if args.since:
            raise ConfigError("invalid_argument", "--since needs a full scan; drop --paths/--items.")
        payload = run_scoped_scan(
            config,
            prior=load_scan(args.from_scan) if args.from_scan is not None else None,
            paths=[path.expanduser().resolve() for path in args.paths],
            item_ids=item_ids,
        )
    elif args.from_scan is not None:
        raise ConfigError("invalid_argument", "scan --from-scan needs --items or --paths naming what to refresh.")
    else:
        payload = run_scan(config, no_snapshot=bool(args.no_snapshot), since_seconds=since_seconds)
    if args.out is not None:
        _write_json_atomically(args.out, payload)
        payload["scan_path"] = str(args.out.resolve())
    if args.text:
        print(render_scan_text(payload, limit=args.limit))
    else:
        _emit_json(payload, compact=bool(args.compact))
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    print(render_scan_text(load_scan(args.from_scan), limit=args.limit))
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
        for parent in act.get("remove_if_empty") or []:
            lines.append(f"         then remove if left empty: {parent}")
    for row in plan.get("skipped") or []:
        lines.append(f"Skipped: {row['item_id']} {', '.join(row['reasons'])} {row['path']}. {row.get('plan_fix', '')}")
    for row in plan.get("reclassified") or []:
        lines.append(f"Changed since the scan: {row['id']} {row['from']} -> {row['to'] or 'gone'} {row['path']}")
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
        for parent in row.get("removed_empty_parents") or []:
            lines.append(f"         removed empty parent {parent}")
    return "\n".join(lines)


def _plan_candidate_paths(args: argparse.Namespace, scan_payload: dict[str, Any], explicit: set[str]) -> set[Path]:
    """Return the targets whose current state can change what this selection plans.

    Live-protected targets are included because they may have gone idle since the scan; primary
    checkouts are not, because no bulk selector can ever remove one.
    """
    paths: set[Path] = set()
    for item in scan_payload.get("items") or []:
        category, cls = item["category"], item["classification"]
        bulk = (
            args.tier is not None
            or (args.worktrees_only and category in {"worktree", "orphan-worktree-dir"})
            or ((args.expired_salvage or args.archive_salvage) and category == "salvage-bundle")
        )
        if args.archive_salvage and category == "salvage-bundle":
            eligible = True
        else:
            eligible = cls in {CLASS_DURABLE, CLASS_LIVE} and not (item.get("details") or {}).get("is_main")
        if cls != CLASS_CACHE and (item["id"] in explicit or (bulk and eligible)):
            paths.add(Path(item["path"]))
    return paths


def _cmd_plan(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    selections = {
        name: expand_ids(getattr(args, name))
        for name in ("items", "salvage_worktrees", "allow_dirty", "archive_items")
    }
    reclassified: list[dict[str, Any]] = []
    if args.from_scan is not None:
        scan_payload = load_scan(args.from_scan)
        explicit = {item_id for ids in selections.values() for item_id in ids}
        paths = _plan_candidate_paths(args, scan_payload, explicit)
        scan_payload, inventory, reclassified = refresh_for_plan(config, scan_payload, paths)
    else:
        inventory = collect_inventory(config)
        scan_payload = {"items": inventory.items, "sizing_mode": (inventory.sizing_modes or ["posix-blocks"])[0]}

    strip_opt: bool | None = None
    if getattr(args, "strip_builds", False):
        strip_opt = True
    elif getattr(args, "no_strip_builds", False):
        strip_opt = False

    plan = build_plan(
        scan_payload=scan_payload,
        config=config,
        item_ids=selections["items"],
        tier=args.tier,
        worktrees_only=bool(args.worktrees_only),
        expired_salvage=bool(args.expired_salvage),
        archive_salvage=bool(args.archive_salvage),
        salvage_worktrees=selections["salvage_worktrees"],
        allow_dirty=selections["allow_dirty"],
        archive_items=selections["archive_items"],
        delete_merged_branches=bool(args.delete_merged_branches),
        strip_builds=strip_opt,
        registered_worktrees=inventory.registered_worktrees,
        checkouts=inventory.checkouts,
        sizer=inventory.sizer,
    )
    if args.from_scan is not None:
        plan["reclassified"] = reclassified

    if args.out is not None:
        _write_json_atomically(args.out, plan)
        plan["plan_path"] = str(args.out.resolve())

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
    scan_payload = run_scan(config, no_snapshot=False)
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

    p_scan.add_argument(
        "--paths", nargs="+", action="extend", type=Path, default=[],
        help="Refresh only targets at or below these paths; saves no snapshot.",
    )
    p_scan.add_argument(
        "--items", nargs="+", action="extend", default=[], metavar="ID",
        help="Refresh only these items of --from-scan. IDs: space or comma separated, or @FILE.",
    )
    p_scan.add_argument(
        "--from-scan", type=Path, default=None, help="Earlier scan JSON to merge a --paths/--items refresh into."
    )
    p_scan.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help=LIMIT_HELP)

    p_report = sub.add_parser("report", help="Print the six-section text report of a saved scan without rescanning.")
    p_report.add_argument("--config", type=Path, default=argparse.SUPPRESS, help=argparse.SUPPRESS)
    p_report.add_argument("--from-scan", type=Path, required=True, help="Scan JSON written by scan --out.")
    p_report.add_argument("--text", action="store_true", default=True, help="Emit text (the only format).")
    p_report.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help=LIMIT_HELP)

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
    p_plan.add_argument("--from-scan", type=Path, default=None, help="Select from a saved scan; candidates are re-checked live, nothing else is rescanned.")
    p_plan.add_argument("--items", nargs="+", action="extend", default=[], help="Scan item IDs to plan: space or comma separated, or @FILE (as for every ID option).")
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
        if args.command == "report":
            return _cmd_report(args)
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
