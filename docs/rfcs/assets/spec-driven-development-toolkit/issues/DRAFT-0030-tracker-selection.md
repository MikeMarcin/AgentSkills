---
schema: "implement-rfc.card.v1"
id: "DRAFT-0030"
title: "Select the existing external tracker with no new service"
status: "Backlog"
rfcs: ["RFC-DRAFT-0008"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0008-AC01"]}
---

# Select the existing external tracker with no new service

[Keep the existing external tracker and report its real capabilities](../rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) · [external-compatibility](../MILESTONES.md#external-compatibility) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the inventory of existing modes, provider selection, root resolution, versioned configuration compatibility and mixed-mode refusal. Preserve the current public entry points.

**Required criteria** — RFC-DRAFT-0008-AC01.

**Verify** — Run the [first compatibility test](../TRACKERS.md#existing-path-without-the-service) unchanged before and after installing the optional preset with no service. Compare effective roots, allowed file deltas and errors.

**Back out** — Remove only the added adapter configuration. Use the original remembered selection and verify tracker identity before any write.
