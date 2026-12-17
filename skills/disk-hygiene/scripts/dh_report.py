"""Human-readable rendering of worktree inventories and the six-section scan report."""
from __future__ import annotations

from pathlib import PurePath
from typing import Any

from dh_classify import CLASS_CACHE, CLASS_DURABLE, CLASS_TRIAGE
from dh_liveness import REASON_CWD, REASON_LOCKED, REASON_PINNED, REASON_RECENT

DEFAULT_LIMIT = 25


def fmt_bytes(num: int) -> str:
    sign = "-" if num < 0 else ""
    val = float(abs(num))
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if val < 1024.0 or unit == "TiB":
            return f"{sign}{val:.1f} {unit}" if unit != "B" else f"{sign}{int(val)} B"
        val /= 1024.0
    return f"{sign}{int(val)} B"


def _sizes(row: dict[str, Any]) -> str:
    return f"logical={fmt_bytes(row['logical_bytes'])} reclaim={fmt_bytes(row['reclaimable_bytes'])}"


def describe_protection(sources: list[dict[str, Any]], *, max_processes: int = 3) -> str:
    """Name the processes, locks, pins and timers behind a live-protected target."""
    parts: list[str] = []
    processes = [src for src in sources if src.get("reason") == REASON_CWD]
    for src in processes[:max_processes]:
        parts.append(f"pid {src['pid']} {src.get('command') or '?'} in {src['cwd']}")
    if len(processes) > max_processes:
        parts.append(f"{len(processes) - max_processes} more processes")
    for src in sources:
        reason = src.get("reason")
        if reason == REASON_LOCKED:
            parts.append(f"git lock on {src['worktree']}")
        elif reason == REASON_PINNED:
            parts.append(f"pinned by {src['glob']}")
        elif reason == REASON_RECENT:
            parts.append(f"recent activity, until {src['protected_until']}")
    return "; ".join(parts)


def summarize_blockers(items: list[dict[str, Any]], checkouts: list[str]) -> list[dict[str, Any]]:
    """Group protected items by the checkout whose processes protect them, largest reclaim first.

    Primary checkouts are left out: closing a session never makes one removable.
    """
    known = set(checkouts)

    def session_dir(cwd: str) -> str:
        path = PurePath(cwd)
        return next((str(p) for p in (path, *path.parents) if str(p) in known), cwd)

    by_cwd: dict[str, dict[str, Any]] = {}
    for item in items:
        if (item.get("details") or {}).get("is_main"):
            continue
        cwds: set[str] = set()
        for src in item.get("protected_by") or []:
            if src.get("reason") != REASON_CWD:
                continue
            where = session_dir(src["cwd"])
            row = by_cwd.setdefault(
                where, {"cwd": where, "processes": {}, "items": 0, "largest_reclaimable_bytes": 0}
            )
            row["processes"][src["pid"]] = src.get("command") or "?"
            cwds.add(where)
        for cwd in cwds:
            row = by_cwd[cwd]
            row["items"] += 1
            # Items nest (build dir in worktree), so a sum would overstate what closing it frees.
            row["largest_reclaimable_bytes"] = max(
                row["largest_reclaimable_bytes"], int(item.get("reclaimable_bytes", 0))
            )
    return sorted(by_cwd.values(), key=lambda row: (-row["largest_reclaimable_bytes"], row["cwd"]))


def _worktree_flags(wt: dict[str, Any]) -> str:
    flags: list[str] = []
    if wt["is_main"]:
        flags.append("MAIN")
    if wt["missing"] or wt["prunable"]:
        flags.append("MISSING")
    else:
        dirty = bool(wt["modified"] or wt["untracked"])
        known = wt.get("status_known", True)
        if wt["merged_into_default"] is True and known and not dirty:
            flags.append("MERGED,CLEAN")
        if wt["merged_into_default"] is False:
            flags.append("UNMERGED")
        if dirty:
            flags.append(f"DIRTY({wt['modified']}m,{wt['untracked']}u)")
        if not known:
            flags.append("STATUS-UNKNOWN")
    if wt["locked"]:
        flags.append("LOCKED")
    if wt["live_protected"]:
        flags.append("LIVE")
    return ",".join(flags) or "OK"


def _worktree_lines(payload: dict[str, Any]) -> list[str]:
    ids = {(it["category"], it["path"]): it["id"] for it in payload.get("items") or []}
    lines: list[str] = []
    rows = payload["worktrees"]
    if not rows:
        lines.append("  (no registered Git worktrees found under configured repo_roots)")
    for wt in rows:
        branch = wt["branch"] or ("detached" if wt["detached"] else "-")
        item_id = ids.get(("worktree", wt["path"]))
        lines.append(
            f"  [{_worktree_flags(wt)}] {item_id + ' ' if item_id else ''}{wt['repo']} ({branch}) "
            f"{_sizes(wt)} {wt['path']}"
        )
        if wt["live_protected"]:
            lines.append(f"      protected: {describe_protection(wt.get('protected_by') or [])}")
    if payload["orphans"]:
        lines.append("Unregistered orphan worktree directories:")
        for orph in payload["orphans"]:
            tag = "LIVE" if orph["live_protected"] else "ORPHAN"
            item_id = ids.get(("orphan-worktree-dir", orph["path"]))
            lines.append(
                f"  [{tag}] {item_id + ' ' if item_id else ''}{orph.get('evidence') or ''} "
                f"{_sizes(orph)} {orph['path']}"
            )
            if orph["live_protected"]:
                lines.append(f"      protected: {describe_protection(orph.get('protected_by') or [])}")
    unverified = payload.get("unverified_worktree_dirs") or []
    if unverified:
        lines.append(f"Other unregistered directories, not orphans and never selected ({len(unverified)}):")
        for row in unverified[:DEFAULT_LIMIT]:
            lines.append(f"  {row['reason']} {row['path']}")
        if len(unverified) > DEFAULT_LIMIT:
            lines.append(f"  ... {len(unverified) - DEFAULT_LIMIT} more")
    return lines


def render_worktrees_text(payload: dict[str, Any]) -> str:
    return "\n".join(["Worktree inventory (size-independent):", *_worktree_lines(payload)])


def _item_lines(items: list[dict[str, Any]], limit: int) -> list[str]:
    ordered = sorted(items, key=lambda it: (-int(it["reclaimable_bytes"]), it["path"]))
    shown = ordered if limit <= 0 else ordered[:limit]
    lines: list[str] = []
    for it in shown:
        archive = " (archive candidate)" if it.get("archive_recommended") else ""
        lines.append(f"  {it['id']} {_sizes(it)} {','.join(it['reason_codes'])}{archive} {it['path']}")
        if it.get("plan_blocked_by"):
            fix = f" {it['plan_fix']}" if it.get("plan_fix") else ""
            lines.append(f"      not plannable ({', '.join(it['plan_blocked_by'])}).{fix}")
    if len(shown) < len(ordered):
        rest = sum(int(it["logical_bytes"]) for it in ordered[len(shown):])
        lines.append(f"  ... {len(ordered) - len(shown)} more, logical={fmt_bytes(rest)} (use --limit 0)")
    return lines or ["  (none)"]


def render_scan_text(payload: dict[str, Any], *, limit: int = DEFAULT_LIMIT) -> str:
    head = payload["headroom"]
    items = payload["items"]
    lines = [f"Disk Hygiene Scan ({payload['generated_at']})"]
    scoped = payload.get("scoped_refresh")
    if scoped:
        lines.append(
            f"Partial refresh of {scoped['items_refreshed']} item(s); everything else and all totals are "
            f"from {scoped['base_generated_at'] or 'no earlier scan'}."
        )
        if scoped["unmatched"]:
            lines.append(f"No item matched: {', '.join(scoped['unmatched'])}")

    lines += [
        "",
        "1. Headroom, growth and liveness",
        f"  {fmt_bytes(head['free_bytes'])} free of {fmt_bytes(head['total_bytes'])} "
        f"({head['free_percent']}% free), APFS local snapshots: {head['apfs_local_snapshots']['count']}",
    ]
    deltas = payload.get("deltas") or {}
    delta = deltas.get("since") or deltas.get("previous")
    if delta:
        lines.append(
            f"  Since {delta['baseline_generated_at']}: free space {fmt_bytes(delta['free_bytes_delta'])}, growing roots:"
        )
        growing = delta["top_growing_roots"]
        lines += [f"    +{fmt_bytes(entry['delta_bytes'])} {entry['root']}" for entry in growing] or ["    none"]
    lines += [f"  WARNING: {warning}" for warning in payload["liveness"]["warnings"]]
    blockers = summarize_blockers(items, [wt["path"] for wt in payload["worktrees"]])
    if blockers:
        lines.append("  Sessions protecting removable items (close them, then refresh or re-plan those items):")
        for row in blockers[:10]:
            processes = [f"{command} {pid}" for pid, command in sorted(row["processes"].items())]
            more = f" and {len(processes) - 4} more" if len(processes) > 4 else ""
            lines.append(
                f"    {row['cwd']}: {', '.join(processes[:4])}{more}; {row['items']} item(s), "
                f"largest reclaim {fmt_bytes(row['largest_reclaimable_bytes'])}"
            )
        if len(blockers) > 10:
            lines.append(f"    ... {len(blockers) - 10} more")

    lines += ["", f"2. Registered worktrees ({len(payload['worktrees'])}) and orphans ({len(payload['orphans'])})"]
    lines += _worktree_lines(payload)

    durable = [it for it in items if it["classification"] == CLASS_DURABLE]
    lines += ["", f"3. Durable reclaimables ({len(durable)}; nested items overlap, so plan for a true total)"]
    lines += _item_lines(durable, limit)

    triage = [it for it in items if it["classification"] == CLASS_TRIAGE]
    lines += ["", f"4. Needs triage ({len(triage)})"]
    lines += _item_lines(triage, limit)

    caches = [it for it in items if it["classification"] == CLASS_CACHE]
    lines += ["", f"5. Bounded caches ({len(caches)}; cap them, never delete them)"]
    for it in caches:
        advice = (it.get("details") or {}).get("cap_advice") or "within budget"
        lines.append(f"  {fmt_bytes(it['logical_bytes'])} {it['path']} ({advice})")
    if not caches:
        lines.append("  (none)")

    findings = payload["structural_findings"]
    lines += ["", f"6. Structural fixes ({len(findings)})"]
    for finding in findings:
        size = finding.get("wasted_bytes", finding.get("total_bytes", 0))
        where = finding.get("pattern") or finding.get("path", "")
        lines.append(f"  [{finding['kind']}] {finding['repo']} {fmt_bytes(size)} {where}: {finding['recommendation']}")
    if not findings:
        lines.append("  (none)")
    return "\n".join(lines)
