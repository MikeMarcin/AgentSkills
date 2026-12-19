---
schema: "implement-rfc.card.v1"
id: "DRAFT-0032"
title: "Distinguish assignment from exclusive ownership"
status: "Backlog"
rfcs: ["RFC-DRAFT-0008"]
depends_on: ["DRAFT-0030"]
metadata: {"criterion_coverage":["RFC-DRAFT-0008-AC04"]}
---

# Distinguish assignment from exclusive ownership

[Keep the existing external tracker and report its real capabilities](../rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) · [external-compatibility](../MILESTONES.md#external-compatibility) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own capability reporting and failure behavior. Verify the precise native guarantees before reporting them. Keep the existing external workflow available.

**Required criteria** — RFC-DRAFT-0008-AC04.

**Verify** — Run the [capability matrix](../TRACKERS.md#capability-tests) with a weak writer, a read-only principal, a missing service and an ambiguous response. Confirm the original selection never changes implicitly.

**Back out** — Disable unsupported automation without disabling ordinary reads or supported legacy actions. Never start another writer.
