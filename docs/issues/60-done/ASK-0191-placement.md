---
schema: "implement-rfc.card.v1"
id: "ASK-0191"
title: "Give the owner a measured placement and recovery decision"
status: "Done"
rfcs: ["RFC-ASK-0033"]
depends_on: ["ASK-0171","ASK-0189","ASK-0190"]
metadata: {"criterion_coverage":["RFC-ASK-0033-AC03"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0033-AC03","outcome":"pass","revision":"ab27dde1427d74b43e253547659d02a7a7fad11b","evidence":{"kind":"observation","detail":"PLACEMENT.md records measured local costs, six-operation recovery, stale and incomplete controls, private routing limits, archive comparison and no-go for remote deployment."}}]
---

# Give the owner a measured placement and recovery decision

[Qualify the toolkit in stages and preserve a way back](../../rfcs/RFC-ASK-0033-adoption.md#acceptance) · [adoption-rehearsal](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#adoption-rehearsal) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the placement comparison, isolation checks and measured rollout report. Keep all exercises on disposable fixtures with no real service changes.

**Required criteria** — RFC-ASK-0033-AC03.

**Verify** — Use the [host comparison](../../rfcs/assets/spec-driven-development-toolkit/ROLLOUT.md#where-to-run-it). Rehearse an outage, a restore and a reverse export, citing the scope of each observation. State which host choices remain unverified.

**Back out** — End at a decision packet. Retain a one-writer local mode and document any cost or recovery gap before enrollment.
