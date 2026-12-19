---
schema: "implement-rfc.card.v1"
id: "DRAFT-0011"
title: "Recover and search a handback from a fresh session"
status: "Backlog"
rfcs: ["RFC-DRAFT-0003"]
depends_on: ["DRAFT-0010"]
metadata: {"criterion_coverage":["RFC-DRAFT-0003-AC03","RFC-DRAFT-0003-AC04"]}
---

# Recover and search a handback from a fresh session

[Bring exact revisions to a human and recover the decision](../rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own frozen handback, destination verification, acknowledgement and standalone search. Use an actual producer reader and a clean destination. Keep optional item links outside the core.

**Required criteria** — RFC-DRAFT-0003-AC03, RFC-DRAFT-0003-AC04.

**Verify** — Drop the acknowledgement and restart the origin. Compare result bytes and pending items, then query by topic after hiding the original chat and clearing the derived index. Refuse a wrong destination and check access isolation.

**Back out** — Keep the original export and delivery ledger. Disable indexing or the adapter independently and recover from the authoritative record.
