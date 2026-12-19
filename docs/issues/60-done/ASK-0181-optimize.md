---
schema: "implement-rfc.card.v1"
id: "ASK-0181"
title: "End an optimization when its declared rule fires"
status: "Done"
rfcs: ["RFC-ASK-0031"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0031-AC02"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0031-AC02","outcome":"pass","revision":"5235e4e02238b717f2616a1b37288884daa8b10c","evidence":{"kind":"observation","detail":"test_experiment used the supplied paired fixture. Rejected 26 ms wrong output and 30 ms at 81 MiB. The 34 ms result missed 32 ms and stopped at three attempts. Drift suppressed effect. Qualified target also stopped."}}]
---

# End an optimization when its declared rule fires

[Find improvements and preserve useful experiments](../../rfcs/RFC-ASK-0031-improvement.md#acceptance) · [learning](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#learning) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the focused brief and comparison checklist. Keep user targets, noise handling and guardrails in the specific brief.

**Required criteria** — RFC-ASK-0031-AC02.

**Verify** — Reproduce the worked comparison in [briefs](../../rfcs/assets/spec-driven-development-toolkit/BRIEFS.md). Show the consequence of a faster wrong result, an incomparable sample and an exhausted budget. Keep the original target visible.

**Back out** — Leave incomplete trials explicitly inconclusive. Return the local experiment to its baseline without discarding the evidence.
