"""Full and path-scoped inventories, and the merge of a scoped refresh into an earlier scan."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import glob as globlib
import json
import os
from pathlib import Path
import threading
from typing import Any

from dh_apfs import SizeIndex
from dh_classify import CLASS_CACHE, CLASS_DURABLE, CLASS_LIVE, CLASS_TRIAGE, classify_all
from dh_config import DiskHygieneConfig
from dh_liveness import LivenessSnapshot, collect_liveness
from dh_plan import PlanRefusalError, annotate_plannability, plannable_worktrees
from dh_snapshots import (
    build_snapshot_record,
    collect_headroom,
    compute_deltas,
    format_iso,
    load_relevant_snapshots,
    save_snapshot,
    utc_now,
)
from dh_worktrees import Scope, collect_worktrees_and_orphans

SCAN_SCHEMA = "disk-hygiene.scan.v1"


@dataclass
class Inventory:
    generated_at: datetime
    liveness: LivenessSnapshot
    sizer: SizeIndex
    items: list[dict[str, Any]]
    structural_findings: list[dict[str, Any]]
    worktrees: list[dict[str, Any]]
    orphans: list[dict[str, Any]]
    unverified_worktree_dirs: list[dict[str, Any]]
    sizing_modes: list[str]
    registered_worktrees: frozenset[Path]
    checkouts: frozenset[Path]


def _walk_targets(config: DiskHygieneConfig) -> list[Path]:
    """Everything a full scan is certain to size, so the walk can overlap the Git queries."""
    targets = [root for root in config.watched_roots()]
    for pattern in (*config.staging_globs, *config.historical_globs):
        targets.extend(Path(match).resolve() for match in globlib.glob(pattern))
    targets.extend(rule.path for rule in config.bounded_caches)
    return targets


def collect_inventory(
    config: DiskHygieneConfig, *, scope: Scope | None = None, classify: bool = True
) -> Inventory:
    generated_at = utc_now()
    liveness = collect_liveness(now_epoch=generated_at.timestamp())
    sizer = SizeIndex()
    walker: threading.Thread | None = None
    if scope is None and classify:
        # Anything this walk fails to index is walked again, and any error raised, on first use.
        walker = threading.Thread(target=sizer.walk_quietly, args=(_walk_targets(config),), daemon=True)
        walker.start()
    inventories, orphans, unverified = collect_worktrees_and_orphans(config, liveness, sizer, scope)
    items: list[dict[str, Any]] = []
    structural: list[dict[str, Any]] = []
    registered = plannable_worktrees(inventories, config)
    checkouts = frozenset(liveness.checkouts)
    if classify:
        items, structural = classify_all(inventories, orphans, config, liveness, sizer, scope)
        annotate_plannability(items, config, registered, checkouts)
    if walker is not None:
        walker.join()
    records = [wt for repo in inventories for wt in repo.worktrees if wt.in_scope]
    return Inventory(
        generated_at=generated_at,
        liveness=liveness,
        sizer=sizer,
        items=items,
        structural_findings=structural,
        worktrees=[wt.to_dict() for wt in records],
        orphans=[orphan.to_dict() for orphan in orphans],
        unverified_worktree_dirs=unverified,
        sizing_modes=sorted({wt.size.sizing_mode for wt in records if not wt.missing}),
        registered_worktrees=registered,
        checkouts=checkouts,
    )


def summarize_worktrees(worktrees: list[dict[str, Any]], orphans: list[dict[str, Any]]) -> dict[str, int]:
    summary = dict.fromkeys(
        (
            "registered_total",
            "missing_prunable",
            "merged_clean_idle",
            "dirty_or_unmerged",
            "locked",
            "live_protected",
        ),
        0,
    )
    for wt in worktrees:
        summary["registered_total"] += 1
        summary["locked"] += bool(wt["locked"])
        summary["live_protected"] += bool(wt["live_protected"])
        if wt["missing"] or wt["prunable"]:
            summary["missing_prunable"] += 1
        elif not wt["is_main"]:
            clean = wt.get("status_known", True) and not wt["modified"] and not wt["untracked"]
            if wt["merged_into_default"] is True and clean:
                summary["merged_clean_idle"] += 1
            else:
                summary["dirty_or_unmerged"] += 1
    summary["unregistered_orphans"] = len(orphans)
    return summary


def _category_totals(items: list[dict[str, Any]]) -> dict[str, int]:
    totals = dict.fromkeys((CLASS_DURABLE, CLASS_TRIAGE, CLASS_CACHE, CLASS_LIVE), 0)
    for item in items:
        totals[item["classification"]] += int(item["reclaimable_bytes"])
    return totals


def _headroom(config: DiskHygieneConfig) -> dict[str, Any]:
    return collect_headroom(config.repo_roots[0] if config.repo_roots else config.config_path.parent)


def run_scan(
    config: DiskHygieneConfig, *, no_snapshot: bool, since_seconds: float | None = None
) -> dict[str, Any]:
    inventory = collect_inventory(config)
    generated_at = inventory.generated_at
    headroom = _headroom(config)
    root_totals = {
        str(root): inventory.sizer.measure(root).reclaimable_bytes for root in config.watched_roots()
    }
    category_totals = _category_totals(inventory.items)
    worktree_summary = summarize_worktrees(inventory.worktrees, inventory.orphans)

    prior_snapshots = load_relevant_snapshots(config.snapshot_dir, generated_at, since_seconds=since_seconds)
    record = build_snapshot_record(
        generated_at=generated_at,
        headroom=headroom,
        root_totals=root_totals,
        category_totals=category_totals,
        worktree_summary=worktree_summary,
    )
    deltas = compute_deltas(record, generated_at, prior_snapshots, since_seconds=since_seconds)
    saved = None if no_snapshot else str(save_snapshot(config.snapshot_dir, record, generated_at))

    sizing_modes = inventory.sizing_modes
    if not sizing_modes:
        anchor = config.repo_roots[0] if config.repo_roots else config.config_path.parent
        sizing_modes = [inventory.sizer.measure(anchor).sizing_mode] if anchor.exists() else ["posix-blocks"]

    return {
        "ok": True,
        "schema": SCAN_SCHEMA,
        "generated_at": format_iso(generated_at),
        "config_path": str(config.config_path),
        "sizing_mode": sizing_modes[0],
        "headroom": headroom,
        "liveness": inventory.liveness.to_summary(),
        "root_totals": root_totals,
        "category_totals": category_totals,
        "deltas": deltas,
        "snapshot_saved": saved,
        "worktree_summary": worktree_summary,
        "worktrees": inventory.worktrees,
        "orphans": inventory.orphans,
        "unverified_worktree_dirs": inventory.unverified_worktree_dirs,
        "items": inventory.items,
        "structural_findings": inventory.structural_findings,
    }


def load_scan(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise PlanRefusalError("scan_not_found", f"Scan file not found: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PlanRefusalError("invalid_scan", f"Failed to parse scan JSON at {path}: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("schema") != SCAN_SCHEMA:
        raise PlanRefusalError("invalid_scan", f"Expected scan schema {SCAN_SCHEMA!r} in {path}.")
    return payload


def run_scoped_scan(
    config: DiskHygieneConfig,
    *,
    prior: dict[str, Any] | None,
    paths: list[Path],
    item_ids: list[str],
) -> dict[str, Any]:
    """Re-inspect only the named targets and everything below them, merged into an earlier scan.

    Never saves a snapshot: totals of the untouched targets are as old as the earlier scan.
    """
    if prior is not None and prior.get("config_path") != str(config.config_path):
        raise PlanRefusalError(
            "scan_config_mismatch",
            f"The earlier scan used config {prior.get('config_path')}, not {config.config_path}.",
        )
    requested = {str(path): path for path in paths}
    by_id = {item["id"]: item for item in (prior or {}).get("items") or []}
    unknown = [item_id for item_id in item_ids if item_id not in by_id]
    if unknown:
        raise PlanRefusalError(
            "unknown_item_id",
            f"Not in the scan given by --from-scan: {', '.join(unknown)}. Use --paths for new targets.",
        )
    requested.update({item_id: Path(by_id[item_id]["path"]) for item_id in item_ids})

    scope = Scope(under=tuple(dict.fromkeys(requested.values())))
    inventory = collect_inventory(config, scope=scope)

    def merge(key: str, fresh: list[dict[str, Any]]) -> list[dict[str, Any]]:
        kept = [row for row in (prior or {}).get(key) or [] if not scope.covers(Path(row["path"]))]
        return kept + fresh

    items = merge("items", inventory.items)
    items.sort(key=lambda it: (it["classification"], -int(it["reclaimable_bytes"]), it["path"]))
    worktrees = merge("worktrees", inventory.worktrees)
    orphans = merge("orphans", inventory.orphans)
    touched = [Path(item["path"]) for item in (*by_id.values(), *inventory.items)]
    findings = [
        finding
        for finding in (prior or {}).get("structural_findings") or []
        if all(os.path.lexists(path) for path in finding.get("paths") or [finding["path"]])
    ]
    payload = dict(prior or {})
    payload.update(
        {
            "ok": True,
            "schema": SCAN_SCHEMA,
            "generated_at": format_iso(inventory.generated_at),
            "config_path": str(config.config_path),
            "sizing_mode": (inventory.sizing_modes or [payload.get("sizing_mode", "posix-blocks")])[0],
            "headroom": _headroom(config),
            "liveness": inventory.liveness.to_summary(),
            "root_totals": payload.get("root_totals") or {},
            "category_totals": _category_totals(items),
            "deltas": payload.get("deltas") or compute_deltas({}, inventory.generated_at, []),
            "snapshot_saved": None,
            "worktree_summary": summarize_worktrees(worktrees, orphans),
            "worktrees": worktrees,
            "orphans": orphans,
            "unverified_worktree_dirs": inventory.unverified_worktree_dirs,
            "items": items,
            "structural_findings": findings,
            "scoped_refresh": {
                "base_generated_at": _base_generated_at(prior),
                "targets": sorted(str(path) for path in scope.under),
                "items_refreshed": len(inventory.items),
                "unmatched": sorted(
                    name
                    for name, path in requested.items()
                    if not any(Scope(under=(path,)).covers(item_path) for item_path in touched)
                ),
            },
        }
    )
    payload.pop("scan_path", None)
    return payload


def _base_generated_at(prior: dict[str, Any] | None) -> str | None:
    if prior is None:
        return None
    return (prior.get("scoped_refresh") or {}).get("base_generated_at") or prior.get("generated_at")


def refresh_for_plan(
    config: DiskHygieneConfig, prior: dict[str, Any], paths: set[Path]
) -> tuple[dict[str, Any], Inventory, list[dict[str, Any]]]:
    """Re-evaluate exactly the candidate targets so a plan never trusts saved liveness or Git state."""
    scope = Scope(exact=frozenset(paths), skip_live_sizing=True)
    inventory = collect_inventory(config, scope=scope)
    before = {item["id"]: item for item in prior.get("items") or [] if Path(item["path"]) in paths}
    after = {item["id"]: item for item in inventory.items}
    payload = dict(prior)
    payload["items"] = [
        item for item in prior.get("items") or [] if item["id"] not in before
    ] + inventory.items
    payload["_stale_ids"] = {item_id: item["path"] for item_id, item in before.items() if item_id not in after}
    reclassified = [
        {
            "id": item_id,
            "path": item["path"],
            "from": item["classification"],
            "to": after[item_id]["classification"] if item_id in after else None,
            "reason_codes": after[item_id]["reason_codes"] if item_id in after else [],
        }
        for item_id, item in sorted(before.items())
        if item_id not in after or after[item_id]["classification"] != item["classification"]
    ]
    return payload, inventory, reclassified
