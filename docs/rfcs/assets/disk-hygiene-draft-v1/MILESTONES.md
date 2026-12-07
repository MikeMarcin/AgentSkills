# Milestones

> Generated from `milestone-plan.json`; edit the JSON, not this view.

Plan: **agentic-disk-hygiene** · Coverage: **complete**

These are integration outcomes, not compulsory agent-launch boundaries.

## inventory-and-diagnosis

The owner can run the read-only disk-hygiene skill from any configured consumer to get an APFS-clone-aware, liveness-protected inventory of growth deltas, all worktrees (regardless of size), durable reclaimables, bounded caches and structural duplication multipliers.

**Work:** `RFC-DRAFT-0001` [AC01, AC02, AC03, AC04, AC05, AC06, AC07]

**Prerequisites:** None

**Completion:**

- Offline fixture tests pass for config isolation, macOS APFS clone/private sizing, live process/lock protection, size-independent worktree and orphan inventory, semantic classification, structural multipliers, snapshot deltas and symlinked two-consumer MASK resolution.

**Boundary:** A complete read-only diagnosis skill package in AgentSkills with zero workspace mutations.

## guarded-pruning-and-declutter

The owner can preview a hash-locked prune, worktree declutter and cold-archive offload plan with set-level APFS reclaim estimates, safely retire clean or salvaged dirty worktrees with bounded TTL or NAS offload, and validate the workflow live against the untouched host clutter.

**Work:** `RFC-DRAFT-0002` [AC01, AC02, AC03, AC04, AC05, AC06, AC09, AC10]

**Prerequisites:** inventory-and-diagnosis

**Completion:**

- Fixture tests verify plan_hash approval, fail-closed live/dirty/symlink precondition re-checks, hard refusals on live-protected and bounded-cache targets, Git-native worktree declutter, compact TTL salvage, and fail-closed copy-verify-delete cold archiving with archive-index logging; live-machine validation against the untouched host clutter passes with owner approval.

**Boundary:** Full on-demand prune, declutter, salvage and cold-archive workflow verified on both fixtures and the real host.

## periodic-watch-and-alerts

The owner can catch overnight disk spikes and accumulating worktree clutter early through stateless threshold checks and opt-in non-daemon schedule templates.

**Work:** `RFC-DRAFT-0002` [AC07, AC08]

**Prerequisites:** guarded-pruning-and-declutter

**Completion:**

- Fixture tests verify headroom, rapid-growth and stale-worktree alert triggers, quiet-window deduplication and valid rendered launchd/cron/prompt templates without modifying system scheduler directories.

**Boundary:** Complete disk-hygiene skill in AgentSkills with watch checks and closeout evidence.

## bpr-shared-cpm-cache

BetterPullReview worktrees share a single per-user CPM_SOURCE_CACHE for pinned source archives and Qt prefixes without duplicating ~1.9 GiB per worktree or compromising build/test isolation.

**Work:** `RFC-DRAFT-0003` [AC01, AC02, AC03, AC04]

**Prerequisites:** None

**Completion:**

- Two BetterPullReview worktrees configure against the shared per-user bpr-cpm-cache without creating build/.cpm-cache, explicit overrides and offline mode work, concurrent provider locking is verified, and compiled build/test outputs stay isolated per worktree.

**Boundary:** Companion BetterPullReview repository change, independently deployable from AgentSkills.
