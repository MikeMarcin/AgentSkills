---
schema: "implement-rfc.card.v1"
id: "ASK-0210"
title: "Implement one live issue through a dedicated skill"
status: "In Progress"
rfcs: []
depends_on: []
metadata: {"criterion_coverage":["AC01","AC02","AC03"]}
---

# Implement one live issue through a dedicated skill

Follow up on [RFC-ASK-0027](../../rfcs/RFC-ASK-0027-issue-first.md),
[ASK-0165](../20-ready/ASK-0165-spec-entry.md) and [ASK-0198](../20-ready/ASK-0198-toolkit-names.md).
User mandate v2 authorizes building the agreed issue entry point and shipping it.
The implementer owns local changes and verification on main. The coordinator
owns the push and fleet deployment.

## Acceptance

- AC01. Route one live issue to the existing implementation workflow. Preserve
  the consumer's tracker and authority, dependency and plan bindings, exact
  evidence and resume state. Support standalone and linked issues without
  expanding the assignment or declaring the enclosing milestone complete.
- AC02. Keep standing-spec and RFC requests distinct and retain explicit
  `implement-spec` issue compatibility. Cover routing, recovery and scope
  boundaries in skill evaluations and exercise shared helpers from two linked
  consumers, including a multi-card plan and failure cases.
- AC03. Add an individual MASK package and the twelfth spec-toolkit member,
  preserving the five RFC bundle bindings. Verify the committed source through
  disposable individual installation and bundle migrations.

## Continuation

Baseline `fa4b423805eae634509bff9eb176333733632732`. The standalone card owns the
scope and acceptance record.
