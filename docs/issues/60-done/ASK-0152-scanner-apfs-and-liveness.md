---
schema: "implement-rfc.card.v1"
id: "ASK-0152"
title: "Disk-hygiene config, APFS-aware sizing, liveness and snapshots"
status: "Done"
rfcs: ["RFC-ASK-0025"]
depends_on: []
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0001"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"e70f4faeca67ee5c7303b5bae0af7f6023ffe92e","evidence":{"kind":"command","detail":"dh_config.py implements --config, DISK_HYGIENE_CONFIG, default ~/.config/disk-hygiene/config.json, fail-closed missing/malformed config errors, init-config --dry-run/--write, optional per-project project.json fail-closed validation, and cold_archive credential refusal; verified by test_ac01_config_missing_init_and_readonly_scan."}},{"criterion":"AC02","outcome":"pass","revision":"e70f4faeca67ee5c7303b5bae0af7f6023ffe92e","evidence":{"kind":"command","detail":"dh_apfs.py queries macOS getattrlist(2) (ATTR_FILE_ALLOCSIZE, ATTR_CMNEXT_PRIVATESIZE, ATTR_CMNEXT_CLONEID, ATTR_CMNEXT_CLONE_REFCNT=0x1000) with posix-blocks/logical-fallback; verified on macOS APFS cp -c 2 MiB clones in test_ac02_apfs_clone_aware_and_portable_fallback_sizing."}},{"criterion":"AC03","outcome":"pass","revision":"e70f4faeca67ee5c7303b5bae0af7f6023ffe92e","evidence":{"kind":"command","detail":"dh_liveness.py collects live process CWDs via lsof -a -d cwd -Fn (with liveness_degraded warning when unavailable), Git worktree locks, recent-activity grace window, and pinned globs; verified with a live subprocess and locked worktree in test_ac03_liveness_protection_cwd_lock_grace_and_degraded."}},{"criterion":"AC07-snapshots","outcome":"pass","revision":"e70f4faeca67ee5c7303b5bae0af7f6023ffe92e","evidence":{"kind":"command","detail":"dh_snapshots.py captures volume headroom, macOS tmutil APFS local snapshots, atomic JSON snapshots and growth deltas; verified in test_ac07_snapshot_growth_deltas_and_two_symlinked_consumers."}}]
---

# Disk-hygiene config, APFS-aware sizing, liveness and snapshots

## Scope and acceptance

Implement [RFC-ASK-0025](../../rfcs/RFC-ASK-0025-disk-hygiene-inventory-and-diagnosis.md)
AC01, AC02, AC03 and the snapshot/delta portion of AC07 in `skills/disk-hygiene/`:

- Personal config schema, optional per-project config loader and `init-config` helper.
- macOS APFS clone-aware sizing via stdlib `ctypes` (`getattrlist` / `getattrlistbulk`:
  `ATTR_FILE_ALLOCSIZE`, `ATTR_CMNEXT_PRIVATESIZE`, `ATTR_CMNEXT_CLONEID`,
  `ATTR_CMNEXT_CLONE_REFCNT`) with portable POSIX/Windows fallbacks.
- Liveness collector (`lsof` active CWDs, Git worktree locks, recent-activity grace window).
- Compact snapshot persistence, APFS local snapshot headroom context (`tmutil`), and
  growth-delta computation.
- Offline fixture tests under `skills/disk-hygiene/tests/` wired into `scripts/run_tests.py`.
