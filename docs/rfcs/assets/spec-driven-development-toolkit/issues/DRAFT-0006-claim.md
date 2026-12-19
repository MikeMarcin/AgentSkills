---
schema: "implement-rfc.card.v1"
id: "DRAFT-0006"
title: "Prevent two sessions from finishing one claim"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: ["DRAFT-0005"]
metadata: {"criterion_coverage":["RFC-DRAFT-0002-AC03","RFC-DRAFT-0002-AC04"]}
---

# Prevent two sessions from finishing one claim

[Coordinate workers without moving Markdown files](../rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the state transitions, version preconditions, session fencing, operation lookup and offline responses. Compare current authority on every protected mutation.

**Required criteria** — RFC-DRAFT-0002-AC03, RFC-DRAFT-0002-AC04.

**Verify** — Use the [race transcript](../PILOT.md#lost-response-and-reassignment), then retry finish against a changed card and a restored authority. Record both the original outcome and latest state. Confirm offline edits survive.

**Back out** — Pause mutations, preserve the journal and compare outstanding effects before explicitly releasing or rebinding.
