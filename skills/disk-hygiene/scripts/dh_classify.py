"""Semantic classification taxonomy and structural multiplier diagnostics."""
from __future__ import annotations

from collections import defaultdict
import glob as globlib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

from dh_apfs import SizeIndex, SizeReport, combine_size_reports
from dh_config import BoundedCacheRule, DiskHygieneConfig
from dh_liveness import LivenessSnapshot, explain_liveness
from dh_snapshots import parse_iso
from dh_worktrees import OrphanWorktreeDir, RepoInventory, Scope, in_scope

CLASS_DURABLE = "durable-reclaimable"
CLASS_TRIAGE = "needs-triage"
CLASS_CACHE = "bounded-cache"
CLASS_LIVE = "live-protected"


def _item_id(category: str, path: Path) -> str:
    digest = hashlib.sha256(f"{category}:{path}".encode("utf-8")).hexdigest()[:12]
    return f"{category}:{digest}"


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _normalize_origin(url: str) -> str:
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]
    return cleaned.lower()


def _parse_size_string(raw: str) -> int | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*([KMGTP]?i?B|[KMGTP])", raw, re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1))
    unit = m.group(2).upper()
    multipliers = {
        "B": 1,
        "K": 1000,
        "KB": 1000,
        "KIB": 1024,
        "M": 1000**2,
        "MB": 1000**2,
        "MIB": 1024**2,
        "G": 1000**3,
        "GB": 1000**3,
        "GIB": 1024**3,
        "T": 1000**4,
        "TB": 1000**4,
        "TIB": 1024**4,
    }
    factor = multipliers.get(unit)
    return int(val * factor) if factor else None


def _probe_tool_cache_cap(rule: BoundedCacheRule) -> int | None:
    if rule.budget_bytes is not None:
        return rule.budget_bytes
    if rule.tool == "ccache":
        exe = shutil.which("ccache")
        if not exe:
            return None
        try:
            proc = subprocess.run(
                [exe, "--get-config", "max_size"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                parsed = _parse_size_string(proc.stdout.strip())
                if parsed and parsed > 0:
                    return parsed
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def _make_item(
    *,
    category: str,
    path: Path,
    classification: str,
    reason_codes: list[str],
    size: SizeReport,
    archive_recommended: bool = False,
    details: dict[str, Any] | None = None,
    protected_by: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": _item_id(category, path),
        "category": category,
        "path": str(path),
        "classification": classification,
        "reason_codes": list(reason_codes),
        "archive_recommended": archive_recommended,
        **size.to_dict(),
    }
    if protected_by:
        item["protected_by"] = protected_by
    if details:
        item["details"] = details
    return item


def _classify_worktrees_and_builds(
    inventories: list[RepoInventory],
    orphans: list[OrphanWorktreeDir],
    config: DiskHygieneConfig,
    liveness: LivenessSnapshot,
    scope: Scope | None,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    idle_build_seconds = config.thresholds.idle_build_days * 86400

    for repo in inventories:
        for wt in repo.worktrees:
            if not wt.in_scope:
                pass
            elif wt.live_protected:
                items.append(
                    _make_item(
                        category="worktree",
                        path=wt.path,
                        classification=CLASS_LIVE,
                        reason_codes=wt.live_reasons,
                        size=wt.size,
                        protected_by=wt.protected_by,
                        details={
                            "repo": wt.repo_name,
                            "repo_root": str(wt.repo_root),
                            "branch": wt.branch,
                            "is_main": wt.is_main,
                        },
                    )
                )
            elif wt.missing or wt.prunable:
                items.append(
                    _make_item(
                        category="worktree",
                        path=wt.path,
                        classification=CLASS_DURABLE,
                        reason_codes=["worktree-missing-prunable"],
                        size=wt.size,
                        details={
                            "repo": wt.repo_name,
                            "repo_root": str(wt.repo_root),
                            "branch": wt.branch,
                            "missing": wt.missing,
                            "prunable": wt.prunable,
                        },
                    )
                )
            elif not wt.is_main:
                if wt.merged_clean:
                    items.append(
                        _make_item(
                            category="worktree",
                            path=wt.path,
                            classification=CLASS_DURABLE,
                            reason_codes=["worktree-merged-clean"],
                            size=wt.size,
                            details={
                                "repo": wt.repo_name,
                                "repo_root": str(wt.repo_root),
                                "branch": wt.branch,
                            },
                        )
                    )
                else:
                    reasons: list[str] = []
                    if wt.modified > 0 or wt.untracked > 0:
                        reasons.append("worktree-dirty")
                    if wt.merged_into_default is False:
                        reasons.append("worktree-unmerged")
                    if not reasons or not wt.status_known:
                        reasons.append("worktree-status-unknown")
                    items.append(
                        _make_item(
                            category="worktree",
                            path=wt.path,
                            classification=CLASS_TRIAGE,
                            reason_codes=reasons,
                            size=wt.size,
                            details={
                                "repo": wt.repo_name,
                                "repo_root": str(wt.repo_root),
                                "branch": wt.branch,
                                "modified": wt.modified,
                                "untracked": wt.untracked,
                                "merged_into_default": wt.merged_into_default,
                            },
                        )
                    )

            # Classify idle ignored build dirs inside main or merged checkouts
            for bdir in wt.build_dirs:
                if bdir.live_reasons:
                    items.append(
                        _make_item(
                            category="build-dir",
                            path=bdir.path,
                            classification=CLASS_LIVE,
                            reason_codes=bdir.live_reasons,
                            size=bdir.size,
                            protected_by=bdir.protected_by,
                            details={
                                "repo": wt.repo_name,
                                "repo_root": str(wt.repo_root),
                                "worktree_path": str(wt.path),
                                "rel_path": bdir.rel_path,
                            },
                        )
                    )
                    continue
                age_sec = liveness.now_epoch - bdir.latest_mtime if bdir.latest_mtime > 0 else 0.0
                if (wt.is_main or wt.merged_into_default is True) and age_sec >= idle_build_seconds:
                    items.append(
                        _make_item(
                            category="build-dir",
                            path=bdir.path,
                            classification=CLASS_DURABLE,
                            reason_codes=["idle-build-dir"],
                            size=bdir.size,
                            details={
                                "repo": wt.repo_name,
                                "repo_root": str(wt.repo_root),
                                "worktree_path": str(wt.path),
                                "rel_path": bdir.rel_path,
                                "idle_days": round(age_sec / 86400.0, 1),
                            },
                        )
                    )

    for orphan in orphans:
        orphan_details = {
            "parent_root": str(orphan.parent_root),
            "evidence": orphan.evidence,
            "gitdir": orphan.gitdir,
        }
        if orphan.live_protected:
            items.append(
                _make_item(
                    category="orphan-worktree-dir",
                    path=orphan.path,
                    classification=CLASS_LIVE,
                    reason_codes=orphan.live_reasons,
                    size=orphan.size,
                    protected_by=orphan.protected_by,
                    details=orphan_details,
                )
            )
        else:
            items.append(
                _make_item(
                    category="orphan-worktree-dir",
                    path=orphan.path,
                    classification=CLASS_DURABLE,
                    reason_codes=["orphan-worktree-dir", orphan.evidence],
                    size=orphan.size,
                    details=orphan_details,
                )
            )

    # Duplicate clones sharing the same normalized Git origin URL across roots
    by_origin: dict[str, list[RepoInventory]] = defaultdict(list)
    for repo in inventories:
        if repo.origin_url:
            by_origin[_normalize_origin(repo.origin_url)].append(repo)
    for norm_origin, group in sorted(by_origin.items()):
        if len(group) < 2:
            continue
        all_paths = [str(r.repo_root) for r in group]
        for repo in group:
            main_wt = repo.worktrees[0]
            if not in_scope(scope, repo.repo_root) or main_wt.live_protected:
                continue
            items.append(
                _make_item(
                    category="duplicate-clone",
                    path=repo.repo_root,
                    classification=CLASS_TRIAGE,
                    reason_codes=["duplicate-origin-clone"],
                    size=main_wt.size,
                    details={
                        "origin_url": repo.origin_url,
                        "normalized_origin": norm_origin,
                        "peer_clones": [p for p in all_paths if p != str(repo.repo_root)],
                    },
                )
            )

    return items


def _classify_salvage(
    config: DiskHygieneConfig, liveness: LivenessSnapshot, sizer: SizeIndex, scope: Scope | None
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if not config.salvage_root.is_dir():
        return items
    cold_configured = config.cold_archive is not None
    try:
        children = sorted(
            (Path(e.path) for e in os.scandir(config.salvage_root) if e.is_dir(follow_symlinks=False)),
            key=lambda p: p.name,
        )
    except OSError:
        return items

    for child in children:
        resolved = _safe_resolve(child)
        manifest_path = resolved / "manifest.json"
        if not in_scope(scope, resolved) or not manifest_path.is_file():
            continue
        size = sizer.measure(resolved)
        protection = explain_liveness(
            resolved,
            liveness,
            config,
            latest_mtime=size.latest_mtime,
            check_recent_activity=False,
        )
        if protection.reasons:
            items.append(
                _make_item(
                    category="salvage-bundle",
                    path=resolved,
                    classification=CLASS_LIVE,
                    reason_codes=protection.reasons,
                    protected_by=protection.sources,
                    size=size,
                )
            )
            continue

        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            items.append(
                _make_item(
                    category="salvage-bundle",
                    path=resolved,
                    classification=CLASS_TRIAGE,
                    reason_codes=["malformed-salvage-manifest"],
                    size=size,
                    archive_recommended=cold_configured,
                )
            )
            continue

        expires_raw = manifest.get("expires_at")
        expires_dt = parse_iso(expires_raw) if isinstance(expires_raw, str) else None
        if expires_dt is not None and expires_dt.timestamp() < liveness.now_epoch:
            items.append(
                _make_item(
                    category="salvage-bundle",
                    path=resolved,
                    classification=CLASS_DURABLE,
                    reason_codes=["expired-salvage"],
                    size=size,
                    archive_recommended=False,
                    details={"expires_at": expires_raw, "source_path": manifest.get("source_path")},
                )
            )
        else:
            items.append(
                _make_item(
                    category="salvage-bundle",
                    path=resolved,
                    classification=CLASS_TRIAGE,
                    reason_codes=["active-salvage"],
                    size=size,
                    archive_recommended=cold_configured,
                    details={"expires_at": expires_raw, "source_path": manifest.get("source_path")},
                )
            )
    return items


def _classify_staging_and_series(
    config: DiskHygieneConfig,
    inventories: list[RepoInventory],
    liveness: LivenessSnapshot,
    known_paths: set[Path],
    sizer: SizeIndex,
    scope: Scope | None,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cold_configured = config.cold_archive is not None

    compiled_patterns: list[re.Pattern[str]] = []
    raw_patterns = list(config.version_series_patterns)
    for repo in inventories:
        if repo.project_config is not None:
            for pat in repo.project_config.version_series_patterns:
                if pat not in raw_patterns:
                    raw_patterns.append(pat)
    for pat in raw_patterns:
        try:
            compiled_patterns.append(re.compile(pat))
        except re.error:
            continue

    matched_entries: list[tuple[Path, str]] = []  # (resolved_path, source_kind)
    seen: set[Path] = set()
    for kind, globs in (("staging", config.staging_globs), ("historical", config.historical_globs)):
        for pattern in globs:
            for raw_match in sorted(globlib.glob(pattern)):
                p = _safe_resolve(Path(raw_match))
                if p in seen or p in known_paths or not p.exists():
                    continue
                seen.add(p)
                matched_entries.append((p, kind))

    # Group versioned series by (parent_dir, series_name)
    series_groups: dict[tuple[Path, str], list[tuple[tuple[int, int], Path, str]]] = defaultdict(list)

    for path, kind in matched_entries:
        name = path.name
        for regex in compiled_patterns:
            m = regex.match(name)
            if m and "series" in m.groupdict() and "rev" in m.groupdict():
                try:
                    rev_num = int(m.group("rev"))
                    sub_raw = m.groupdict().get("subrev")
                    sub_num = int(sub_raw) if sub_raw is not None else 0
                except ValueError:
                    continue
                series_name = m.group("series")
                series_groups[(path.parent, series_name)].append(((rev_num, sub_num), path, kind))
                break

    superseded_paths: set[Path] = set()
    for (_parent, series_name), members in sorted(series_groups.items()):
        if len(members) < 2:
            continue
        members.sort(key=lambda item: (item[0], item[1].name))
        latest_rev, latest_path, _latest_kind = members[-1]
        for rev_tuple, path, _kind in members[:-1]:
            superseded_paths.add(path)
            if not in_scope(scope, path):
                continue
            size = sizer.measure(path)
            protection = explain_liveness(
                path,
                liveness,
                config,
                latest_mtime=size.latest_mtime,
                check_recent_activity=True,
            )
            if protection.reasons:
                items.append(
                    _make_item(
                        category="versioned-series",
                        path=path,
                        classification=CLASS_LIVE,
                        reason_codes=protection.reasons,
                        protected_by=protection.sources,
                        size=size,
                        details={"series": series_name, "revision": rev_tuple[0], "latest_path": str(latest_path)},
                    )
                )
            else:
                items.append(
                    _make_item(
                        category="versioned-series",
                        path=path,
                        classification=CLASS_DURABLE,
                        reason_codes=["superseded-version-series"],
                        size=size,
                        archive_recommended=cold_configured,
                        details={
                            "series": series_name,
                            "revision": rev_tuple[0],
                            "latest_revision": latest_rev[0],
                            "latest_path": str(latest_path),
                        },
                    )
                )

    for path, kind in matched_entries:
        if path in superseded_paths or not in_scope(scope, path):
            continue
        size = sizer.measure(path)
        protection = explain_liveness(
            path,
            liveness,
            config,
            latest_mtime=size.latest_mtime,
            check_recent_activity=True,
        )
        category = "historical-artifact" if kind == "historical" else "staging-dir"
        if protection.reasons:
            items.append(
                _make_item(
                    category=category,
                    path=path,
                    classification=CLASS_LIVE,
                    reason_codes=protection.reasons,
                    protected_by=protection.sources,
                    size=size,
                )
            )
        else:
            reason = "historical-artifact" if kind == "historical" else "staging-unclassified"
            items.append(
                _make_item(
                    category=category,
                    path=path,
                    classification=CLASS_TRIAGE,
                    reason_codes=[reason],
                    size=size,
                    archive_recommended=cold_configured,
                )
            )

    return items


def _classify_agent_logs(
    config: DiskHygieneConfig, liveness: LivenessSnapshot, sizer: SizeIndex, scope: Scope | None
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    cold_configured = config.cold_archive is not None
    for root in config.agent_log_roots:
        if not root.is_dir():
            continue
        try:
            children = sorted(
                (Path(e.path) for e in os.scandir(root) if e.is_dir(follow_symlinks=False)),
                key=lambda p: p.name,
            )
        except OSError:
            continue
        for child in children:
            resolved = _safe_resolve(child)
            if not in_scope(scope, resolved):
                continue
            size = sizer.measure(resolved)
            protection = explain_liveness(
                resolved,
                liveness,
                config,
                latest_mtime=size.latest_mtime,
                check_recent_activity=True,
            )
            if protection.reasons:
                items.append(
                    _make_item(
                        category="agent-log",
                        path=resolved,
                        classification=CLASS_LIVE,
                        reason_codes=protection.reasons,
                        protected_by=protection.sources,
                        size=size,
                    )
                )
                continue

            # Detect target workspace path from optional metadata.json
            target_path: Path | None = None
            meta_file = resolved / "metadata.json"
            if meta_file.is_file():
                try:
                    meta = json.loads(meta_file.read_text(encoding="utf-8"))
                    raw_target = meta.get("worktree_path") or meta.get("project_path")
                    if isinstance(raw_target, str) and raw_target.strip():
                        target_path = Path(raw_target)
                except (OSError, json.JSONDecodeError):
                    target_path = None

            if target_path is not None and not target_path.exists():
                items.append(
                    _make_item(
                        category="agent-log",
                        path=resolved,
                        classification=CLASS_DURABLE,
                        reason_codes=["orphaned-agent-log"],
                        size=size,
                        details={"missing_worktree_path": str(target_path)},
                    )
                )
            else:
                items.append(
                    _make_item(
                        category="agent-log",
                        path=resolved,
                        classification=CLASS_TRIAGE,
                        reason_codes=["historical-agent-log"],
                        size=size,
                        archive_recommended=cold_configured,
                    )
                )
    return items


def _classify_bounded_caches(
    config: DiskHygieneConfig, sizer: SizeIndex, scope: Scope | None
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for rule in config.bounded_caches:
        if not in_scope(scope, rule.path) or not rule.path.exists():
            continue
        size = sizer.measure(rule.path)
        budget = _probe_tool_cache_cap(rule)
        uncapped = budget is None
        over_budget = budget is not None and size.logical_bytes > budget
        reasons = ["bounded-shared-cache"]
        advice: str | None = None
        if over_budget:
            reasons.append("cache-over-budget")
            advice = (
                f"Shared cache '{rule.name}' ({size.logical_bytes} bytes) exceeds budget "
                f"({budget} bytes); lower or enforce its size cap instead of wiping the cache."
            )
        elif uncapped:
            reasons.append("cache-uncapped")
            advice = (
                f"Shared cache '{rule.name}' has no configured size cap; set 'budget_bytes' "
                "or a native tool max-size limit rather than deleting it."
            )
        items.append(
            _make_item(
                category="bounded-cache",
                path=rule.path,
                classification=CLASS_CACHE,
                reason_codes=reasons,
                size=size,
                archive_recommended=False,
                details={
                    "cache_name": rule.name,
                    "tool": rule.tool,
                    "current_bytes": size.logical_bytes,
                    "budget_bytes": budget,
                    "over_budget": over_budget,
                    "uncapped": uncapped,
                    "cap_advice": advice,
                },
            )
        )
    return items


def detect_structural_findings(
    inventories: list[RepoInventory],
    config: DiskHygieneConfig,
    sizer: SizeIndex,
) -> list[dict[str, Any]]:
    """Detect repeated per-worktree shareable caches and oversized per-worktree build dirs."""
    findings: list[dict[str, Any]] = []
    for repo in inventories:
        existing_wts = [wt for wt in repo.worktrees if not wt.missing and not wt.bare and wt.path.is_dir()]
        patterns = list(config.shareable_cache_patterns)
        dup_threshold = config.thresholds.duplicate_cache_threshold_bytes
        over_threshold = config.thresholds.oversized_build_threshold_bytes

        if repo.project_config is not None:
            for pat in repo.project_config.shareable_cache_patterns:
                if pat not in patterns:
                    patterns.append(pat)
            if repo.project_config.duplicate_cache_threshold_bytes is not None:
                dup_threshold = repo.project_config.duplicate_cache_threshold_bytes
            if repo.project_config.oversized_build_threshold_bytes is not None:
                over_threshold = repo.project_config.oversized_build_threshold_bytes

        if len(existing_wts) >= 2:
            for pat in patterns:
                matched_paths: list[Path] = []
                matched_reports: list[SizeReport] = []
                for wt in existing_wts:
                    cand = wt.path / pat
                    if cand.is_dir() and not cand.is_symlink():
                        matched_paths.append(cand)
                        matched_reports.append(sizer.measure(cand))
                if len(matched_paths) < 2:
                    continue
                combined = combine_size_reports(matched_reports)
                total_logical = combined["logical_bytes"]
                total_physical = combined["reclaimable_bytes"]
                single_copy = max((r.logical_bytes for r in matched_reports), default=0)
                wasted_bytes = max(0, total_physical - single_copy)
                if wasted_bytes >= dup_threshold or (total_logical >= dup_threshold and wasted_bytes > 0):
                    findings.append(
                        {
                            "kind": "duplicated-worktree-cache",
                            "repo": repo.repo_name,
                            "repo_root": str(repo.repo_root),
                            "pattern": pat,
                            "worktree_count": len(matched_paths),
                            "paths": [str(p) for p in matched_paths],
                            "total_bytes": total_logical,
                            "wasted_bytes": wasted_bytes,
                            "recommendation": (
                                f"Configure a single shared per-user cache for '{pat}' across "
                                f"{repo.repo_name} worktrees instead of deleting individual copies."
                            ),
                        }
                    )

        for wt in existing_wts:
            for bdir in wt.build_dirs:
                if bdir.size.logical_bytes >= over_threshold:
                    findings.append(
                        {
                            "kind": "oversized-build-dir",
                            "repo": repo.repo_name,
                            "repo_root": str(repo.repo_root),
                            "worktree_path": str(wt.path),
                            "path": str(bdir.path),
                            "rel_path": bdir.rel_path,
                            "total_bytes": bdir.size.logical_bytes,
                            "reclaimable_bytes": bdir.size.reclaimable_bytes,
                            "recommendation": (
                                f"Build directory '{bdir.rel_path}' exceeds the configured "
                                f"{over_threshold}-byte warning threshold; consider trimming test/debug outputs."
                            ),
                        }
                    )

    findings.sort(key=lambda f: (-int(f.get("wasted_bytes", f.get("total_bytes", 0))), str(f.get("repo", ""))))
    return findings


def classify_all(
    inventories: list[RepoInventory],
    orphans: list[OrphanWorktreeDir],
    config: DiskHygieneConfig,
    liveness: LivenessSnapshot,
    sizer: SizeIndex | None = None,
    scope: Scope | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (items, structural findings); a scoped run yields only in-scope items and no findings."""
    sizer = sizer or SizeIndex()
    known_paths: set[Path] = set()
    for repo in inventories:
        known_paths.add(repo.repo_root)
        for wt in repo.worktrees:
            known_paths.add(wt.path)
    for orphan in orphans:
        known_paths.add(orphan.path)
    for cache in config.bounded_caches:
        known_paths.add(cache.path)

    items: list[dict[str, Any]] = []
    items.extend(_classify_worktrees_and_builds(inventories, orphans, config, liveness, scope))
    items.extend(_classify_salvage(config, liveness, sizer, scope))
    items.extend(_classify_staging_and_series(config, inventories, liveness, known_paths, sizer, scope))
    items.extend(_classify_agent_logs(config, liveness, sizer, scope))
    items.extend(_classify_bounded_caches(config, sizer, scope))

    items.sort(key=lambda it: (it["classification"], -int(it["reclaimable_bytes"]), it["path"]))
    structural = detect_structural_findings(inventories, config, sizer) if scope is None else []
    return items, structural
