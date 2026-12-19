---
schema: "implement-rfc.card.v1"
id: "DRAFT-0008"
title: "Rehearse switching a legacy project without two writers"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: ["DRAFT-0005","DRAFT-0006","DRAFT-0007"]
metadata: {"criterion_coverage":["RFC-DRAFT-0002-AC06"]}
---

# Rehearse switching a legacy project without two writers

[Coordinate workers without moving Markdown files](../rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) · [compatible-intake](../MILESTONES.md#compatible-intake) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own import inventory, frozen writer selection, high-water checks, legacy projection and reversible export. Use the [rehearsal](../ROLLOUT.md#switch-one-project).

**Required criteria** — RFC-DRAFT-0002-AC06.

**Verify** — Exercise an incomplete history, a burned reservation, an open human review and a later shared allocation. Refuse conflicting writers. Compare round-tripped state, counters and unresolved obligations before enabling the old writer.

**Back out** — Stay read-only on any mismatch. Keep the captured source, operation journal and reconciliation report.
