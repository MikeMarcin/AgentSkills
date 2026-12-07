---
schema: "implement-rfc.card.v1"
id: "DRAFT-0005"
title: "Stateless periodic watch and opt-in schedule templates"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: ["DRAFT-0004"]
---

# Stateless periodic watch and opt-in schedule templates

## Scope and acceptance

Implement [RFC-DRAFT-0002](../rfcs/RFC-DRAFT-0002-disk-hygiene-pruning-declutter-and-watch.md)
AC07–AC08 in `skills/disk-hygiene/`:

- `watch --check --json` evaluating headroom floor, rapid growth delta, and stale
  worktree count thresholds with quiet-window deduplication and zero workspace mutations.
- `watch --render-schedule <launchd|cron|prompt>` emitting opt-in non-daemon
  schedule templates without writing to system scheduler directories.
- Fixture tests covering threshold triggers, quiet window and valid plist output.
