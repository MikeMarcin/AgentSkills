---
schema: "implement-rfc.card.v1"
id: "DRAFT-0007"
title: "Release only dependents whose evidence is satisfied"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: ["DRAFT-0006","DRAFT-0011"]
metadata: {"criterion_coverage":["RFC-DRAFT-0002-AC05"]}
---

# Release only dependents whose evidence is satisfied

[Coordinate workers without moving Markdown files](../rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the optional adapter that verifies handback and landing receipts and the resulting eligibility calculation. Keep human decisions within review, Git access inside the repository integration and authority changes in the coordinator.

**Required criteria** — RFC-DRAFT-0002-AC05.

**Verify** — Drive the [evidence table](../PILOT.md#evidence-gates) through the public client. Withdraw a verdict, change a base and inject a cycle. Recheck after claim and before finish.

**Back out** — Disconnect the adapter and mark unresolved edges blocked. Preserve prior receipts and explicit legacy semantics.
