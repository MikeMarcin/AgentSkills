---
schema: "implement-rfc.card.v1"
id: "DRAFT-0010"
title: "Put an exact candidate in a human decision inbox"
status: "Backlog"
rfcs: ["RFC-DRAFT-0003"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0003-AC01","RFC-DRAFT-0003-AC02"]}
---

# Put an exact candidate in a human decision inbox

[Bring exact revisions to a human and recover the decision](../rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own publication, private notification, revision identity and partial decision handling. Preserve existing producer protections and offline intake. Verify the installed producer contract before choosing any adapter.

**Required criteria** — RFC-DRAFT-0003-AC01, RFC-DRAFT-0003-AC02.

**Verify** — Use one uncommitted candidate and a second unanswered choice. Interrupt delivery and replay both the same decision and a changed decision. Verify recipient count, immutable material, attribution and selective invalidation.

**Back out** — Turn off delivery and use the protected local review and export path. Preserve pending and superseded choices.
