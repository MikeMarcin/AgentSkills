---
schema: "implement-rfc.card.v1"
id: "ASK-0193"
title: "Select the existing external tracker with no new service"
status: "Done"
rfcs: ["RFC-ASK-0034"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0034-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0034-AC01","outcome":"pass","revision":"7a59f3bb771d75dbc940d849621113e55e7c5bec","evidence":{"kind":"observation","detail":"Installed project and remembered private Git modes inventoried via project_config.py and issue_board.py. No other provider configured. Baseline binding and lifecycle public tests passed without coordinator."}}]
---

# Select the existing external tracker with no new service

[Keep the existing external tracker and report its real capabilities](../../rfcs/RFC-ASK-0034-external-trackers.md#acceptance) · [external-compatibility](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#external-compatibility) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the inventory of existing modes, provider selection, root resolution, versioned configuration compatibility and mixed-mode refusal. Preserve the current public entry points.

**Required criteria** — RFC-ASK-0034-AC01.

**Verify** — Run the [first compatibility test](../../rfcs/assets/spec-driven-development-toolkit/TRACKERS.md#existing-path-without-the-service) unchanged before and after installing the optional preset with no service. Compare effective roots, allowed file deltas and errors.

**Back out** — Remove only the added adapter configuration. Use the original remembered selection and verify tracker identity before any write.
