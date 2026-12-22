"""Deterministic guarded prune/declutter/archive plan builder with APFS set-level math."""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any, Iterable

from dh_apfs import SizeIndex, SizeReport, combine_size_reports
from dh_classify import CLASS_CACHE, CLASS_DURABLE, CLASS_LIVE, CLASS_TRIAGE
from dh_config import DiskHygieneConfig
from dh_snapshots import format_iso, utc_now
from dh_worktrees import NESTED_WORKTREE_CONTAINERS, RepoInventory

PLAN_SCHEMA = "disk-hygiene.plan.v1"

ACTION_ORDER = {
    "git-worktree-prune": 0,
    "salvage-and-remove-worktree": 1,
    "git-worktree-remove": 2,
    "archive-and-remove": 3,
    "remove-build-dir": 4,
    "reap-expired-salvage": 5,
    "remove-dir": 6,
}

# Categories where --strip-builds defaults to True when cold_archive.strip_builds_default is True
CHECKOUT_STRIP_CATEGORIES = {
    "worktree",
    "orphan-worktree-dir",
    "duplicate-clone",
    "staging-dir",
    "versioned-series",
}


class PlanRefusalError(Exception):
    """Raised when plan creation fails closed due to safety refusals or invalid selection."""

    def __init__(self, code: str, message: str, refusals: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.refusals = refusals or []

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
            },
        }
        if self.refusals:
            payload["refusals"] = self.refusals
        return payload


def _safe_resolve(path: Path) -> Path:
    try:
        return path.resolve()
    except OSError:
        return path


def _is_strict_descendant(child: Path, ancestor: Path) -> bool:
    if child == ancestor:
        return False
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False


def _is_same_or_descendant(child: Path, ancestor: Path) -> bool:
    if child == ancestor:
        return True
    try:
        child.relative_to(ancestor)
        return True
    except ValueError:
        return False


def glob_static_base(pattern: str) -> Path | None:
    """Return the resolved static directory prefix before the first glob wildcard."""
    expanded = os.path.expanduser(pattern)
    parts = Path(expanded).parts
    if not parts:
        return None
    static_parts: list[str] = []
    for part in parts:
        if any(ch in part for ch in ("*", "?", "[")):
            break
        static_parts.append(part)
    if not static_parts:
        return None
    base = Path(*static_parts)
    if not base.is_absolute():
        return None
    resolved = _safe_resolve(base)
    if resolved == Path(resolved.anchor):
        return None
    return resolved


def _normalize_glob_for_resolved_base(pattern: str) -> tuple[Path, str] | None:
    expanded = os.path.expanduser(pattern)
    parts = Path(expanded).parts
    if not parts:
        return None
    static_parts: list[str] = []
    rest_parts: list[str] = []
    hit_wild = False
    for part in parts:
        if not hit_wild and not any(ch in part for ch in ("*", "?", "[")):
            static_parts.append(part)
        else:
            hit_wild = True
            rest_parts.append(part)
    if not static_parts:
        return None
    base = Path(*static_parts)
    if not base.is_absolute():
        return None
    resolved_base = _safe_resolve(base)
    if resolved_base == Path(resolved_base.anchor):
        return None
    if rest_parts:
        norm_pattern = str(resolved_base.joinpath(*rest_parts))
    else:
        norm_pattern = str(resolved_base)
    return resolved_base, norm_pattern


def is_bounded_cache_path(target: Path, config: DiskHygieneConfig) -> bool:
    """Return True if target equals, is inside, or encloses any configured bounded cache."""
    resolved = _safe_resolve(target)
    for rule in config.bounded_caches:
        cache_path = _safe_resolve(rule.path)
        if _is_same_or_descendant(resolved, cache_path) or _is_same_or_descendant(cache_path, resolved):
            return True
    return False


def _match_allowed_root(target: Path, config: DiskHygieneConfig) -> Path | None:
    """Find the configured watched root or glob base strictly containing target."""
    # Direct watched roots (repo_roots, worktree_roots, agent_log_roots, salvage_root)
    for root in config.watched_roots():
        if _is_strict_descendant(target, root):
            return root
    # Configured staging_globs and historical_globs
    target_str = str(target)
    for raw_glob in (*config.staging_globs, *config.historical_globs):
        norm = _normalize_glob_for_resolved_base(raw_glob)
        if norm is None:
            continue
        base, norm_pat = norm
        if _is_strict_descendant(target, base) and (
            fnmatch.fnmatch(target_str, norm_pat) or fnmatch.fnmatch(target_str, os.path.expanduser(raw_glob))
        ):
            return base
    return None


def is_watched_repo(repo_root: Path, config: DiskHygieneConfig) -> bool:
    resolved = _safe_resolve(repo_root)
    return any(_is_same_or_descendant(resolved, _safe_resolve(root)) for root in config.repo_roots)


def plannable_worktrees(inventories: Iterable[RepoInventory], config: DiskHygieneConfig) -> frozenset[Path]:
    """Linked worktrees, wherever they live, that Git registers to a repository in repo_roots."""
    return frozenset(
        wt.path
        for repo in inventories
        if is_watched_repo(repo.repo_root, config)
        for wt in repo.worktrees[1:]
    )


def validate_containment_and_symlinks(
    target: Path,
    config: DiskHygieneConfig,
    *,
    expect_exists: bool = True,
    allow_equal_repo_root: bool = False,
    registered_worktrees: Iterable[Path] = (),
) -> list[str]:
    """Verify target is strictly inside a configured watched root with zero symlink escapes.

    `registered_worktrees` are linked worktrees Git itself lists for a watched repository. They
    (and paths inside them) are contained by that registration, so every component of their path
    is checked for symlinks rather than only those below a configured root.
    """
    reasons: list[str] = []
    if ".." in target.parts:
        reasons.append("path_traversal")
    if not target.is_absolute():
        reasons.append("non_absolute_path")
        return reasons

    matched_root = _match_allowed_root(target, config)
    if matched_root is None and allow_equal_repo_root:
        for rr in config.repo_roots:
            if _is_same_or_descendant(target, _safe_resolve(rr)):
                matched_root = _safe_resolve(rr)
                break
    if matched_root is None and any(_is_same_or_descendant(target, wt) for wt in registered_worktrees):
        matched_root = Path(target.anchor)
    if matched_root is None:
        reasons.append("outside_watched_root")

    if expect_exists:
        try:
            st = os.lstat(target)
        except OSError:
            reasons.append("target_missing")
            return list(dict.fromkeys(reasons))
        if stat.S_ISLNK(st.st_mode):
            reasons.append("symlink_escape")

    # Walk every component from matched_root down to target and reject any symlink hop
    if matched_root is not None:
        try:
            rel_parts = target.relative_to(matched_root).parts
        except ValueError:
            rel_parts = ()
        cur = matched_root
        for part in rel_parts:
            cur = cur / part
            try:
                comp_st = os.lstat(cur)
            except OSError:
                break
            if stat.S_ISLNK(comp_st.st_mode):
                reasons.append("symlink_escape")
                break

    if expect_exists and "symlink_escape" not in reasons:
        resolved = _safe_resolve(target)
        if matched_root is not None:
            if allow_equal_repo_root:
                ok_inside = _is_same_or_descendant(resolved, matched_root)
            else:
                ok_inside = _is_strict_descendant(resolved, matched_root)
            if not ok_inside:
                reasons.append("symlink_escape")
                reasons.append("outside_watched_root")

    return list(dict.fromkeys(reasons))


def capture_target_identity(target: Path) -> dict[str, Any]:
    """Capture lstat device/inode/kind identity for TOCTOU verification at apply time."""
    try:
        st = os.lstat(target)
    except OSError:
        return {"exists": False, "dev": None, "ino": None, "kind": "missing"}
    if stat.S_ISLNK(st.st_mode):
        kind = "symlink"
    elif stat.S_ISDIR(st.st_mode):
        kind = "dir"
    elif stat.S_ISREG(st.st_mode):
        kind = "file"
    else:
        kind = "other"
    return {
        "exists": True,
        "dev": int(st.st_dev),
        "ino": int(st.st_ino),
        "kind": kind,
    }


def nested_checkouts(target: Path, checkouts: Iterable[Path]) -> list[Path]:
    """Registered checkouts on disk strictly inside target; deleting target would destroy them."""
    return sorted(
        path for path in checkouts if _is_strict_descendant(path, target) and os.path.lexists(path / ".git")
    )


def containment_errors(
    action_name: str,
    target: Path,
    repo_root: str | None,
    config: DiskHygieneConfig,
    registered_worktrees: Iterable[Path],
    checkouts: Iterable[Path],
) -> list[str]:
    """Return why target may not be acted on; scan, plan and apply all ask this one question.

    `registered_worktrees` may be removed wherever they live; `checkouts` are every checkout Git
    lists, none of which may disappear as a side effect of removing something around it.
    """
    if action_name == "git-worktree-prune":
        if not repo_root:
            errors = ["missing_repo_root"]
        else:
            errors = validate_containment_and_symlinks(
                Path(repo_root), config, expect_exists=True, allow_equal_repo_root=True
            )
        if target.exists() or target.is_symlink():
            errors.append("target_unexpectedly_exists")
        return errors
    errors = validate_containment_and_symlinks(target, config, registered_worktrees=registered_worktrees)
    if is_bounded_cache_path(target, config):
        errors.append("bounded_cache_refused")
    # Cold archive copies and verifies the contents first, so it destroys nothing.
    if action_name != "archive-and-remove" and nested_checkouts(target, checkouts):
        errors.append("contains_registered_worktree")
    return errors


def annotate_plannability(
    items: list[dict[str, Any]],
    config: DiskHygieneConfig,
    registered_worktrees: Iterable[Path],
    checkouts: Iterable[Path],
) -> None:
    """Mark items `plan` would refuse on containment, with what to change first."""
    for item in items:
        if item["classification"] in {CLASS_LIVE, CLASS_CACHE}:
            continue
        details = item.get("details") or {}
        action_name, _, _ = _determine_action_and_preconditions(
            item, mode="prune", delete_merged_branches=False, strip_builds=None, config=config
        )
        repo_root = details.get("repo_root")
        target = Path(item["path"])
        errors = containment_errors(action_name, target, repo_root, config, registered_worktrees, checkouts)
        if not errors:
            continue
        item["plan_blocked_by"] = errors
        if "contains_registered_worktree" in errors:
            inner = ", ".join(str(path) for path in nested_checkouts(target, checkouts))
            item["plan_fix"] = f"Remove the registered worktrees inside it first: {inner}"
        elif "outside_watched_root" not in errors:
            continue
        elif repo_root and not is_watched_repo(Path(repo_root), config):
            item["plan_fix"] = f"Add {repo_root!r} to 'repo_roots'."
        elif item["category"] in {"staging-dir", "historical-artifact"}:
            item["plan_fix"] = f"Its glob has no wildcard; list {item['path'] + '/*'!r} to remove its children."


def overlaps_registered_checkout(target: Path, checkouts: Iterable[Path], config: DiskHygieneConfig) -> bool:
    """Return True if target is, holds or belongs to a checkout Git lists.

    Worktree containers inside a checkout (`<repo>/.claude/worktrees`) hold separate directories,
    so what lies below one does not belong to the checkout around it.
    """
    resolved = _safe_resolve(target)
    roots = [_safe_resolve(root) for root in config.worktree_roots]
    for checkout in checkouts:
        if _is_same_or_descendant(checkout, resolved):
            return True
        if not _is_strict_descendant(resolved, checkout):
            continue
        containers = [*roots, *(checkout / sub for sub in NESTED_WORKTREE_CONTAINERS)]
        if not any(_is_strict_descendant(resolved, c) and _is_strict_descendant(c, checkout) for c in containers):
            return True
    return False


def empty_parent_candidates(target: Path, repo_root: Path | None, config: DiskHygieneConfig) -> list[Path]:
    """Return target's parents strictly inside its worktree root, innermost first."""
    roots = [_safe_resolve(root) for root in config.worktree_roots]
    if repo_root is not None:
        roots.extend(_safe_resolve(repo_root / sub) for sub in NESTED_WORKTREE_CONTAINERS)
    containing = [root for root in roots if _is_strict_descendant(target, root)]
    if not containing:
        return []
    root = max(containing, key=lambda path: len(path.parts))
    return [parent for parent in target.parents if _is_strict_descendant(parent, root)]


def _canonical_action_for_hash(act: dict[str, Any]) -> dict[str, Any]:
    canonical = {
        "action": act["action"],
        "item_id": act["item_id"],
        "category": act["category"],
        "path": act["path"],
        "repo_root": act.get("repo_root"),
        "worktree_path": act.get("worktree_path"),
        "branch": act.get("branch"),
        "delete_merged_branch": bool(act.get("delete_merged_branch", False)),
        "allow_dirty": bool(act.get("allow_dirty", False)),
        "strip_builds": bool(act.get("strip_builds", False)),
        "target_identity": act["target_identity"],
        "preconditions": act["preconditions"],
    }
    if act.get("remove_if_empty"):
        canonical["remove_if_empty"] = list(act["remove_if_empty"])
    return canonical


def compute_plan_hash(plan_payload: dict[str, Any]) -> str:
    """Compute deterministic SHA-256 hash over canonical plan actions and target identities."""
    canonical = {
        "schema": plan_payload.get("schema", PLAN_SCHEMA),
        "config_path": plan_payload.get("config_path"),
        "actions": [_canonical_action_for_hash(a) for a in plan_payload.get("actions", [])],
    }
    blob = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _determine_action_and_preconditions(
    item: dict[str, Any],
    *,
    mode: str,  # "prune", "salvage", "allow-dirty", "archive"
    delete_merged_branches: bool,
    strip_builds: bool | None,
    config: DiskHygieneConfig,
) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Map a classified scan item and selection mode to (action_name, extra_fields, preconditions)."""
    cat = item["category"]
    details = item.get("details") or {}
    reasons = set(item.get("reason_codes") or [])

    base_pre: dict[str, Any] = {
        "require_watched_root": True,
        "forbid_symlink_escape": True,
        "require_not_live": True,
        "require_not_bounded_cache": True,
        "require_identity_match": True,
        "require_git_clean": False,
        "require_git_merged": False,
        "require_git_missing": False,
        "require_unregistered_orphan": False,
        "require_expired_salvage": False,
    }
    extra: dict[str, Any] = {
        "repo_root": details.get("repo_root"),
        "worktree_path": details.get("worktree_path"),
        "branch": details.get("branch"),
        "delete_merged_branch": False,
        "allow_dirty": False,
        "strip_builds": False,
    }

    if mode == "archive":
        default_strip = (
            bool(config.cold_archive.strip_builds_default)
            if config.cold_archive is not None and cat in CHECKOUT_STRIP_CATEGORIES
            else False
        )
        extra["strip_builds"] = default_strip if strip_builds is None else bool(strip_builds)
        return "archive-and-remove", extra, base_pre

    if mode == "salvage":
        return "salvage-and-remove-worktree", extra, base_pre

    if cat == "worktree":
        if "worktree-missing-prunable" in reasons or details.get("missing") or details.get("prunable"):
            base_pre["require_git_missing"] = True
            return "git-worktree-prune", extra, base_pre
        if mode == "allow-dirty":
            extra["allow_dirty"] = True
            extra["delete_merged_branch"] = bool(delete_merged_branches)
            return "git-worktree-remove", extra, base_pre
        base_pre["require_git_clean"] = True
        base_pre["require_git_merged"] = True
        extra["delete_merged_branch"] = bool(delete_merged_branches)
        return "git-worktree-remove", extra, base_pre

    if cat == "orphan-worktree-dir":
        base_pre["require_unregistered_orphan"] = True
        return "remove-dir", extra, base_pre

    if cat == "build-dir":
        return "remove-build-dir", extra, base_pre

    if cat == "salvage-bundle":
        if "expired-salvage" in reasons:
            base_pre["require_expired_salvage"] = True
            return "reap-expired-salvage", extra, base_pre
        return "remove-dir", extra, base_pre

    return "remove-dir", extra, base_pre


def build_plan(
    *,
    scan_payload: dict[str, Any],
    config: DiskHygieneConfig,
    item_ids: list[str] | None = None,
    tier: str | None = None,
    worktrees_only: bool = False,
    expired_salvage: bool = False,
    archive_salvage: bool = False,
    salvage_worktrees: list[str] | None = None,
    allow_dirty: list[str] | None = None,
    archive_items: list[str] | None = None,
    delete_merged_branches: bool = False,
    strip_builds: bool | None = None,
    registered_worktrees: Iterable[Path] = (),
    checkouts: Iterable[Path] = (),
    sizer: SizeIndex | None = None,
) -> dict[str, Any]:
    """Build a deterministic guarded prune/declutter/archive plan with set-level APFS math."""
    item_ids = list(item_ids or [])
    salvage_worktrees = list(salvage_worktrees or [])
    allow_dirty = list(allow_dirty or [])
    archive_items = list(archive_items or [])
    sizer = sizer or SizeIndex()

    if tier is not None and tier != "safe-durable":
        raise PlanRefusalError(
            "invalid_tier",
            f"Unsupported --tier {tier!r}; only 'safe-durable' is supported.",
        )

    has_any_selector = bool(
        item_ids
        or tier
        or worktrees_only
        or expired_salvage
        or archive_salvage
        or salvage_worktrees
        or allow_dirty
        or archive_items
    )
    if not has_any_selector:
        raise PlanRefusalError(
            "no_selection",
            "Specify at least one selection filter (--tier safe-durable, --worktrees-only, "
            "--expired-salvage, --archive-salvage, --items, --salvage-worktrees, --allow-dirty, or --archive-items).",
        )

    all_items: list[dict[str, Any]] = list(scan_payload.get("items") or [])
    by_id: dict[str, dict[str, Any]] = {it["id"]: it for it in all_items}
    stale_ids: dict[str, str] = scan_payload.get("_stale_ids") or {}

    # Track selected items as item_id -> (item_dict, mode)
    selected: dict[str, tuple[dict[str, Any], str]] = {}
    refusals: list[dict[str, Any]] = []

    def _refuse(code: str, reason: str, *, item_id: str, item: dict[str, Any] | None = None) -> None:
        refusals.append(
            {
                "code": code,
                "item_id": item_id,
                "path": item["path"] if item else None,
                "category": item["category"] if item else None,
                "classification": item["classification"] if item else None,
                "reason": reason,
            }
        )
        if item and item.get("protected_by"):
            refusals[-1]["protected_by"] = item["protected_by"]
        if item and item.get("plan_fix"):
            refusals[-1]["plan_fix"] = item["plan_fix"]

    # Bulk durable selectors (silently skip live-protected, bounded-cache, needs-triage)
    if tier == "safe-durable":
        for it in all_items:
            if it["classification"] == CLASS_DURABLE:
                selected[it["id"]] = (it, "prune")

    if worktrees_only:
        for it in all_items:
            if it["classification"] == CLASS_DURABLE and it["category"] in {"worktree", "orphan-worktree-dir"}:
                selected[it["id"]] = (it, "prune")

    if expired_salvage:
        for it in all_items:
            if it["classification"] == CLASS_DURABLE and it["category"] == "salvage-bundle":
                selected[it["id"]] = (it, "prune")

    if archive_salvage:
        if config.cold_archive is None:
            raise PlanRefusalError(
                "cold_archive_not_configured",
                "Cannot plan --archive-salvage because 'cold_archive' is not configured.",
            )
        for it in all_items:
            if it["category"] == "salvage-bundle" and it["classification"] != CLASS_LIVE:
                selected[it["id"]] = (it, "archive")

    # Explicit ID selectors — validate every requested target and refuse violations fail-closed
    allow_dirty_set = set(allow_dirty)
    salvage_set = set(salvage_worktrees)
    archive_set = set(archive_items)

    # Refuse conflicting explicit mode flags on the same item ID rather than silently overwriting.
    for iid in sorted(
        (allow_dirty_set & salvage_set)
        | (allow_dirty_set & archive_set)
        | (salvage_set & archive_set)
    ):
        _refuse(
            "conflicting_item_modes",
            f"Item ID {iid!r} was supplied to multiple conflicting action flags.",
            item_id=iid,
        )

    explicit_requests: list[tuple[str, str]] = []
    for iid in item_ids:
        if iid in salvage_set or iid in allow_dirty_set or iid in archive_set:
            continue
        explicit_requests.append((iid, "prune"))
    for iid in allow_dirty:
        explicit_requests.append((iid, "allow-dirty"))
    for iid in salvage_worktrees:
        explicit_requests.append((iid, "salvage"))
    for iid in archive_items:
        explicit_requests.append((iid, "archive"))

    for iid, mode in explicit_requests:
        it = by_id.get(iid)
        if it is None and iid in stale_ids:
            _refuse(
                "stale_scan_item",
                f"{stale_ids[iid]} is no longer {iid!r}: it was removed, changed kind, or is a build dir "
                "idle for less than idle_build_days.",
                item_id=iid,
            )
            continue
        if it is None:
            _refuse("unknown_item_id", f"Item ID {iid!r} was not found in the scan inventory.", item_id=iid)
            continue

        cls = it["classification"]
        cat = it["category"]
        details = it.get("details") or {}
        target_path = Path(it["path"])

        if cls == CLASS_LIVE:
            _refuse(
                "live_protected_refused",
                f"Cannot plan removal or offload of live-protected item ({', '.join(it.get('reason_codes') or [])}).",
                item_id=iid,
                item=it,
            )
            continue

        if cls == CLASS_CACHE or is_bounded_cache_path(target_path, config):
            _refuse(
                "bounded_cache_refused",
                "Cannot plan removal of a bounded shared cache; manage via size caps instead.",
                item_id=iid,
                item=it,
            )
            continue

        if cat == "worktree" and details.get("is_main") is True:
            _refuse(
                "main_worktree_refused",
                "Cannot remove the primary repository checkout worktree.",
                item_id=iid,
                item=it,
            )
            continue

        if mode == "archive":
            if config.cold_archive is None:
                _refuse(
                    "cold_archive_not_configured",
                    "Cannot plan archive-and-remove because 'cold_archive' is not configured.",
                    item_id=iid,
                    item=it,
                )
                continue
            if cat == "worktree" and (details.get("missing") or details.get("prunable")):
                _refuse(
                    "invalid_archive_target",
                    "Cannot archive a missing/prunable worktree directory.",
                    item_id=iid,
                    item=it,
                )
                continue
            selected[iid] = (it, "archive")
            continue

        if mode == "salvage":
            if cat != "worktree" or details.get("missing") or details.get("prunable"):
                _refuse(
                    "invalid_salvage_target",
                    "salvage-and-remove-worktree requires an existing non-main Git worktree.",
                    item_id=iid,
                    item=it,
                )
                continue
            selected[iid] = (it, "salvage")
            continue

        if mode == "allow-dirty":
            if cat != "worktree":
                _refuse(
                    "invalid_allow_dirty_target",
                    "--allow-dirty applies only to registered Git worktree items.",
                    item_id=iid,
                    item=it,
                )
                continue
            selected[iid] = (it, "allow-dirty")
            continue

        # Standard explicit --items prune mode
        if cat == "worktree" and cls == CLASS_TRIAGE:
            _refuse(
                "dirty_or_unmerged_worktree_refused",
                "Refusing to plan git-worktree-remove on dirty or unmerged worktree without "
                "--salvage-worktrees <ID> or explicit --allow-dirty <ID>.",
                item_id=iid,
                item=it,
            )
            continue

        selected[iid] = (it, "prune")

    if refusals:
        raise PlanRefusalError(
            "plan_refused",
            f"Refused to plan {len(refusals)} target(s) due to safety guardrails.",
            refusals=refusals,
        )

    # Build candidate action entries and check watched-root containment / symlink escape
    explicit_ids = {iid for iid, _mode in explicit_requests}
    skipped: list[dict[str, Any]] = []
    raw_actions: list[dict[str, Any]] = []
    for iid, (it, mode) in selected.items():
        action_name, extra, preconditions = _determine_action_and_preconditions(
            it,
            mode=mode,
            delete_merged_branches=delete_merged_branches,
            strip_builds=strip_builds,
            config=config,
        )
        target_path = Path(it["path"])
        errors = containment_errors(
            action_name, target_path, extra.get("repo_root"), config, registered_worktrees, checkouts
        )
        if errors and iid not in explicit_ids:
            # A bulk selector takes what is eligible; only a named target fails the whole plan.
            row = {"item_id": iid, "path": it["path"], "reasons": errors}
            skipped.append({**row, "plan_fix": it["plan_fix"]} if it.get("plan_fix") else row)
            continue
        if errors:
            _refuse(
                errors[0],
                f"Target failed safety containment/symlink checks: {', '.join(errors)}",
                item_id=iid,
                item=it,
            )
            continue

        identity = capture_target_identity(target_path)
        parents: list[Path] = []
        if it["category"] in {"worktree", "orphan-worktree-dir"}:
            repo_root = Path(extra["repo_root"]) if extra["repo_root"] else None
            parents = empty_parent_candidates(target_path, repo_root, config)
        raw_actions.append(
            {
                "action": action_name,
                "item_id": iid,
                "category": it["category"],
                "classification": it["classification"],
                "path": str(target_path),
                "repo_root": extra["repo_root"],
                "worktree_path": extra["worktree_path"],
                "branch": extra["branch"],
                "delete_merged_branch": extra["delete_merged_branch"],
                "allow_dirty": extra["allow_dirty"],
                "strip_builds": extra["strip_builds"],
                "target_identity": identity,
                "preconditions": preconditions,
                "remove_if_empty": [str(parent) for parent in parents],
                "reason_codes": list(it.get("reason_codes") or []),
            }
        )

    if refusals:
        raise PlanRefusalError(
            "plan_refused",
            f"Refused to plan {len(refusals)} target(s) due to containment or symlink checks.",
            refusals=refusals,
        )

    # Deduplicate subsumed child targets (e.g., build-dir inside a worktree also being removed)
    removed_dir_paths = [
        Path(a["path"])
        for a in raw_actions
        if a["action"] != "git-worktree-prune" and a["target_identity"]["exists"]
    ]
    kept_actions: list[dict[str, Any]] = []
    subsumed_count = 0
    for act in raw_actions:
        p = Path(act["path"])
        if act["action"] != "git-worktree-prune" and any(_is_strict_descendant(p, parent) for parent in removed_dir_paths):
            subsumed_count += 1
            continue
        kept_actions.append(act)

    # Canonical deterministic ordering
    kept_actions.sort(key=lambda a: (ACTION_ORDER.get(a["action"], 99), a["path"], a["item_id"]))

    # Measure each existing target (a shared sizer answers from the inventory walk)
    size_reports: list[SizeReport] = []
    warnings: list[str] = []
    for idx, act in enumerate(kept_actions, start=1):
        act["action_id"] = f"act-{idx:03d}"
        if act["action"] == "git-worktree-prune" or not act["target_identity"]["exists"]:
            rep = SizeReport()
        else:
            rep = sizer.measure(act["path"])
            size_reports.append(rep)
        act["estimated_bytes"] = rep.to_dict()

    combined = combine_size_reports(size_reports)
    if combined["shared_clone_bytes"] > 0:
        warnings.append(
            f"Selected targets share {combined['shared_clone_bytes']} bytes in APFS clone groups "
            "with external clones not included in this plan; those shared extents will not be freed "
            "unless all clones in the group are removed."
        )

    sizing_mode = (
        size_reports[0].sizing_mode
        if size_reports
        else str(scan_payload.get("sizing_mode") or "posix-blocks")
    )

    excluded_summary = {
        "live_protected_count": sum(1 for it in all_items if it["classification"] == CLASS_LIVE),
        "bounded_cache_count": sum(1 for it in all_items if it["classification"] == CLASS_CACHE),
        "needs_triage_count": sum(
            1 for it in all_items if it["classification"] == CLASS_TRIAGE and it["id"] not in selected
        ),
        "subsumed_child_count": subsumed_count,
    }

    plan: dict[str, Any] = {
        "ok": True,
        "schema": PLAN_SCHEMA,
        "generated_at": format_iso(utc_now()),
        "config_path": str(config.config_path),
        "sizing_mode": sizing_mode,
        "estimated_logical_bytes": combined["logical_bytes"],
        "estimated_private_bytes": combined["private_bytes"],
        "estimated_shared_clone_bytes": combined["shared_clone_bytes"],
        "estimated_reclaim_bytes": combined["reclaimable_bytes"],
        "warnings": warnings,
        "actions": kept_actions,
        "excluded": excluded_summary,
        "skipped": skipped,
    }
    plan["plan_hash"] = compute_plan_hash(plan)
    return plan
