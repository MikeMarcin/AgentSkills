---
schema: "implement-rfc.card.v1"
id: "DRAFT-0022"
title: "Show a proposed correction with its evidence and scope"
status: "Backlog"
rfcs: ["RFC-DRAFT-0006"]
depends_on: ["DRAFT-0021","DRAFT-0014"]
metadata: {"criterion_coverage":["RFC-DRAFT-0006-AC02"]}
---

# Show a proposed correction with its evidence and scope

[Curate guidance and retrieve sealed evidence](../rfcs/RFC-DRAFT-0006-curator.md#acceptance) · [curation](../MILESTONES.md#curation) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own classification and proposed diffs with provenance, affected links and effective revision. Include a failure with a credible retest trigger.

**Required criteria** — RFC-DRAFT-0006-AC02.

**Verify** — Run the [backend case](../evidence/REFERENCE-CASES.md#backend-change) plus a still-valid older control. Review the proposed change, modify the source, reject stale application, then repeat on stable inputs to check idempotency.

**Back out** — Revert only the accepted guidance diff and re-evaluate its successors. Preserve the original experiment and decision.
