---
schema: "implement-rfc.card.v1"
id: "ASK-0169"
title: "Prevent two sessions from finishing one claim"
status: "In Progress"
rfcs: ["RFC-ASK-0028"]
depends_on: ["ASK-0168"]
metadata: {"criterion_coverage":["RFC-ASK-0028-AC03","RFC-ASK-0028-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Prevent two sessions from finishing one claim

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the state transitions, version preconditions, session fencing, operation lookup and offline responses. Compare current authority on every protected mutation.

**Required criteria** — RFC-ASK-0028-AC03, RFC-ASK-0028-AC04.

**Verify** — Use the [race transcript](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#lost-response-and-reassignment), then retry finish against a changed card and a restored authority. Record both the original outcome and latest state. Confirm offline edits survive.

**Back out** — Pause mutations, preserve the journal and compare outstanding effects before explicitly releasing or rebinding.
