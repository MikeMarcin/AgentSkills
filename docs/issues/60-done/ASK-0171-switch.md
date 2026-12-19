---
schema: "implement-rfc.card.v1"
id: "ASK-0171"
title: "Rehearse switching a legacy project without two writers"
status: "Done"
rfcs: ["RFC-ASK-0028"]
depends_on: ["ASK-0168","ASK-0169","ASK-0170"]
metadata: {"criterion_coverage":["RFC-ASK-0028-AC06"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0028-AC06","outcome":"pass","revision":"c9557fa2cd6f29f9fe3f09db4e1837c990b2eb8f","evidence":{"kind":"observation","detail":"test_legacy_rehearsal rejected shallow and bounded history, refused a competing allocator and old restore, rebound the active claim, restored two pending reviews and projected an unsupported edge as blocked. Burned 6, shared 7, next legacy 8."}}]
---

# Rehearse switching a legacy project without two writers

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [compatible-intake](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#compatible-intake) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own import inventory, frozen writer selection, high-water checks, legacy projection and reversible export. Use the [rehearsal](../../rfcs/assets/spec-driven-development-toolkit/ROLLOUT.md#switch-one-project).

**Required criteria** — RFC-ASK-0028-AC06.

**Verify** — Exercise an incomplete history, a burned reservation, an open human review and a later shared allocation. Refuse conflicting writers. Compare round-tripped state, counters and unresolved obligations before enabling the old writer.

**Back out** — Stay read-only on any mismatch. Keep the captured source, operation journal and reconciliation report.
