---
schema: "implement-rfc.card.v1"
id: "ASK-0169"
title: "Prevent two sessions from finishing one claim"
status: "Done"
rfcs: ["RFC-ASK-0028"]
depends_on: ["ASK-0168"]
metadata: {"criterion_coverage":["RFC-ASK-0028-AC03","RFC-ASK-0028-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0028-AC03","outcome":"pass","revision":"f1f7b9b7f0fb76901a1d49ff8703137279482abb","evidence":{"kind":"observation","detail":"Two independent CLI processes raced one snapshot in test_shared_board.Shared.test_sessions. One won. Following reassignment the original receipt and new owner differed, stale mutations failed, and a disconnected edit survived revision and epoch changes."}},{"criterion":"RFC-ASK-0028-AC04","outcome":"pass","revision":"f1f7b9b7f0fb76901a1d49ff8703137279482abb","evidence":{"kind":"observation","detail":"Two independent CLI processes raced one snapshot in test_shared_board.Shared.test_sessions. One won. Following reassignment the original receipt and new owner differed, stale mutations failed, and a disconnected edit survived revision and epoch changes."}}]
---

# Prevent two sessions from finishing one claim

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the state transitions, version preconditions, session fencing, operation lookup and offline responses. Compare current authority on every protected mutation.

**Required criteria** — RFC-ASK-0028-AC03, RFC-ASK-0028-AC04.

**Verify** — Use the [race transcript](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#lost-response-and-reassignment), then retry finish against a changed card and a restored authority. Record both the original outcome and latest state. Confirm offline edits survive.

**Back out** — Pause mutations, preserve the journal and compare outstanding effects before explicitly releasing or rebinding.
