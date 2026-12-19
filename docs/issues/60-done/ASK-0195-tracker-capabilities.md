---
schema: "implement-rfc.card.v1"
id: "ASK-0195"
title: "Distinguish assignment from exclusive ownership"
status: "Done"
rfcs: ["RFC-ASK-0034"]
depends_on: ["ASK-0193"]
metadata: {"criterion_coverage":["RFC-ASK-0034-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0034-AC04","outcome":"pass","revision":"2d781bbc2577bd39d89baa53983af6ddfcb15049","evidence":{"kind":"observation","detail":"test_filing.CapabilityMatrix compared advisory, unavailable, conditional, changed version, read-only and inconclusive results. test_filing refused exclusive Git claims. test_shared_board exercised real local contention and response loss without fallback."}}]
---

# Distinguish assignment from exclusive ownership

[Keep the existing external tracker and report its real capabilities](../../rfcs/RFC-ASK-0034-external-trackers.md#acceptance) · [external-compatibility](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#external-compatibility) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own capability reporting and failure behavior. Verify the precise native guarantees before reporting them. Keep the existing external workflow available.

**Required criteria** — RFC-ASK-0034-AC04.

**Verify** — Run the [capability matrix](../../rfcs/assets/spec-driven-development-toolkit/TRACKERS.md#capability-tests) with a weak writer, a read-only principal, a missing service and an ambiguous response. Confirm the original selection never changes implicitly.

**Back out** — Disable unsupported automation without disabling ordinary reads or supported legacy actions. Never start another writer.
