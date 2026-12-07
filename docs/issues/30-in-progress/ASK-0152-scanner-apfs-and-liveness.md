---
schema: "implement-rfc.card.v1"
id: "ASK-0152"
title: "Disk-hygiene config, APFS-aware sizing, liveness and snapshots"
status: "In Progress"
rfcs: ["RFC-ASK-0025"]
depends_on: []
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0001"}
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
