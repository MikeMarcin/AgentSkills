---
schema: "implement-rfc.card.v1"
id: "DRAFT-0018"
title: "End an optimization when its declared rule fires"
status: "Backlog"
rfcs: ["RFC-DRAFT-0005"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0005-AC02"]}
---

# End an optimization when its declared rule fires

[Find improvements and preserve useful experiments](../rfcs/RFC-DRAFT-0005-improvement.md#acceptance) · [learning](../MILESTONES.md#learning) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own the focused brief and comparison checklist. Keep user targets, noise handling and guardrails in the specific brief.

**Required criteria** — RFC-DRAFT-0005-AC02.

**Verify** — Reproduce the worked comparison in [briefs](../BRIEFS.md). Show the consequence of a faster wrong result, an incomparable sample and an exhausted budget. Keep the original target visible.

**Back out** — Leave incomplete trials explicitly inconclusive. Return the local experiment to its baseline without discarding the evidence.
