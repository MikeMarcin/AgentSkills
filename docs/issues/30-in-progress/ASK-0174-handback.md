---
schema: "implement-rfc.card.v1"
id: "ASK-0174"
title: "Recover and search a handback from a fresh session"
status: "In Progress"
rfcs: ["RFC-ASK-0029"]
depends_on: ["ASK-0173"]
metadata: {"criterion_coverage":["RFC-ASK-0029-AC03","RFC-ASK-0029-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Recover and search a handback from a fresh session

[Bring exact revisions to a human and recover the decision](../../rfcs/RFC-ASK-0029-attended-review.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own frozen handback, destination verification, acknowledgement and standalone search. Use an actual producer reader and a clean destination. Keep optional item links outside the core.

**Required criteria** — RFC-ASK-0029-AC03, RFC-ASK-0029-AC04.

**Verify** — Drop the acknowledgement and restart the origin. Compare result bytes and pending items, then query by topic after hiding the original chat and clearing the derived index. Refuse a wrong destination and check access isolation.

**Back out** — Keep the original export and delivery ledger. Disable indexing or the adapter independently and recover from the authoritative record.
