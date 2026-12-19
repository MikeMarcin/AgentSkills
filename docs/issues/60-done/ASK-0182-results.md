---
schema: "implement-rfc.card.v1"
id: "ASK-0182"
title: "Recover a useful negative result or an unlanded win"
status: "Done"
rfcs: ["RFC-ASK-0031"]
depends_on: ["ASK-0181"]
metadata: {"criterion_coverage":["RFC-ASK-0031-AC03"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0031-AC03","outcome":"pass","revision":"19dc27f067b4f7b532c6e34e672679369ab6827f","evidence":{"kind":"observation","detail":"test_retrieval returned a rejected and uncommitted qualified result by workload and attached only the intended landing. A local projection of the supplied historical case was found by receiver sparse changes 2048 with unknown landing."}}]
---

# Recover a useful negative result or an unlanded win

[Find improvements and preserve useful experiments](../../rfcs/RFC-ASK-0031-improvement.md#acceptance) · [learning](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#learning) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own portable measurement records and retrieval by terms and conditions. Reuse existing result files through explicit mappings. Keep lifecycle facts independent.

**Required criteria** — RFC-ASK-0031-AC03.

**Verify** — From a fresh directory use no issue number to find the historical receiver result and a rejected fast path. Verify conditions, identities and retest triggers. Attach a later synthetic landing to the latter's replacement only.

**Back out** — Retain the original files and remove the derived index. A direct text search must still identify the unarchived records.
