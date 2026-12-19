---
schema: "implement-rfc.card.v1"
id: "ASK-0185"
title: "Show a proposed correction with its evidence and scope"
status: "In Progress"
rfcs: ["RFC-ASK-0032"]
depends_on: ["ASK-0184","ASK-0177"]
metadata: {"criterion_coverage":["RFC-ASK-0032-AC02"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Show a proposed correction with its evidence and scope

[Curate guidance and retrieve sealed evidence](../../rfcs/RFC-ASK-0032-curator.md#acceptance) · [curation](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#curation) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own classification and proposed diffs with provenance, affected links and effective revision. Include a failure with a credible retest trigger.

**Required criteria** — RFC-ASK-0032-AC02.

**Verify** — Run the [backend case](../../rfcs/assets/spec-driven-development-toolkit/evidence/REFERENCE-CASES.md#backend-change) plus a still-valid older control. Review the proposed change, modify the source, reject stale application, then repeat on stable inputs to check idempotency.

**Back out** — Revert only the accepted guidance diff and re-evaluate its successors. Preserve the original experiment and decision.
