# Agentic disk hygiene proposal

An unadopted portable pack for diagnosing, safely pruning and watching agentic disk
usage across workspaces, worktrees, build folders, superseded asset revisions and
agent state directories — plus an upstream fix to stop duplicating pinned package
caches across `BetterPullReview` worktrees.

Four outcomes:

1. **Inventory and diagnosis** (`skills/disk-hygiene` in `AgentSkills`) — APFS-aware,
   liveness-aware, snapshot-diffing read-only scanner and worktree/artifact taxonomy.
2. **Guarded pruning, worktree decluttering and cold-archive offload**
   (`skills/disk-hygiene` in `AgentSkills`) — two-phase `plan` /
   `apply --approve-plan` cleanup, size-independent worktree declutter, compact TTL
   salvage, fail-closed copy→verify→delete cold archiving to an optional NAS/external
   target with a local archive index, and live validation on the owner's untouched
   clutter.
3. **Periodic watch and alerts** (`skills/disk-hygiene` in `AgentSkills`) — stateless
   threshold and growth-rate checks with opt-in non-daemon scheduling templates.
4. **Shared `CPM_SOURCE_CACHE` across worktrees** (companion cross-repo RFC targeting
   `BetterPullReview`) — eliminate per-worktree duplication of pinned dependency
   archives and prebuilt Qt prefixes while keeping build/test isolation intact.

## Pack contents

- [RFC-DRAFT-0001: Semantic disk-hygiene inventory, APFS-aware sizing and diagnosis](rfcs/RFC-DRAFT-0001-disk-hygiene-inventory-and-diagnosis.md)
- [RFC-DRAFT-0002: Guarded pruning, worktree decluttering, salvage TTL and periodic watch](rfcs/RFC-DRAFT-0002-disk-hygiene-pruning-declutter-and-watch.md)
- [RFC-DRAFT-0003: Shared per-user `CPM_SOURCE_CACHE` across `BetterPullReview` worktrees](rfcs/RFC-DRAFT-0003-bpr-shared-cpm-source-cache.md)
- [Design record](DECISIONS.md), including terminology, checks, readiness and confirmation
- [Proposed cards](issues/)
- [Canonical plan](milestone-plan.json) and [generated view](MILESTONES.md)
- [Implementation entrypoint](IMPLEMENTATION_PROMPT.md)
- [Plan schema](milestone-plan.schema.json), copied from the `implement-rfc` kit

No live IDs, baseline, implementation evidence or execution eligibility exist yet.
