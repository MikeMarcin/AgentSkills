---
schema: "implement-rfc.card.v1"
id: "ASK-0156"
title: "Stateless periodic watch and opt-in schedule templates"
status: "In Progress"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0155"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0005"}
---

# Stateless periodic watch and opt-in schedule templates

## Scope and acceptance

Implement [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
AC07–AC08 in `skills/disk-hygiene/`:

- `watch --check --json` evaluating headroom floor, rapid growth delta, and stale
  worktree count thresholds with quiet-window deduplication and zero workspace mutations.
- `watch --render-schedule <launchd|cron|prompt>` emitting opt-in non-daemon
  schedule templates without writing to system scheduler directories.
- Fixture tests covering threshold triggers, quiet window and valid plist output.
