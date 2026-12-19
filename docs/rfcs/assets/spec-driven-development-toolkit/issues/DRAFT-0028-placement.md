---
schema: "implement-rfc.card.v1"
id: "DRAFT-0028"
title: "Give the owner a measured placement and recovery decision"
status: "Backlog"
rfcs: ["RFC-DRAFT-0007"]
depends_on: ["DRAFT-0008","DRAFT-0026","DRAFT-0027"]
metadata: {"criterion_coverage":["RFC-DRAFT-0007-AC03"]}
---

# Give the owner a measured placement and recovery decision

[Qualify the toolkit in stages and preserve a way back](../rfcs/RFC-DRAFT-0007-adoption.md#acceptance) · [adoption-rehearsal](../MILESTONES.md#adoption-rehearsal) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the placement comparison, isolation checks and measured rollout report. Keep all exercises on disposable fixtures with no real service changes.

**Required criteria** — RFC-DRAFT-0007-AC03.

**Verify** — Use the [host comparison](../ROLLOUT.md#where-to-run-it). Rehearse an outage, a restore and a reverse export, citing the scope of each observation. State which host choices remain unverified.

**Back out** — End at a decision packet. Retain a one-writer local mode and document any cost or recovery gap before enrollment.
