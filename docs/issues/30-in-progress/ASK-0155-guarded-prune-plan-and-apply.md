---
schema: "implement-rfc.card.v1"
id: "ASK-0155"
title: "Guarded prune plan/apply, worktree declutter and TTL salvage"
status: "In Progress"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0153"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0004"}
---

# Guarded prune plan/apply, worktree declutter and TTL salvage

## Scope and acceptance

Implement [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
AC01–AC05 in `skills/disk-hygiene/`:

- Deterministic `plan --json` with `plan_hash`, set-level APFS clone-group
  reclaimable estimates, and explicit safety preconditions.
- `apply --plan PATH --approve-plan HASH --json` with immediate fail-closed
  precondition re-verification (live, dirty, symlink escape, containment) and hard
  refusals for `live-protected` and `bounded-cache`.
- Git-native worktree declutter (`git worktree prune`, `git worktree remove`,
  opt-in safe `git branch -d`) and orphan directory cleanup.
- `salvage-and-remove-worktree` producing verified compact bundle/patch/untracked
  archives with `manifest.json` TTL (`expires_at`) plus `reap-expired-salvage`.
- Update `skills/disk-hygiene/SKILL.md` with the preview/approval prune workflow
  and add fixture tests.
