---
schema: "implement-rfc.card.v1"
id: "DRAFT-0002"
title: "Resume the same authored work under both command names"
status: "Backlog"
rfcs: ["RFC-DRAFT-0001"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0001-AC02","RFC-DRAFT-0001-AC03"]}
---

# Resume the same authored work under both command names

[Start with one issue and keep the authored plan](../rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) · [compatible-intake](../MILESTONES.md#compatible-intake) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own skill discovery, compatible forwarding and plan intake. Read existing MASK declarations first. Reuse one implementation and one consumer context.

**Required criteria** — RFC-DRAFT-0001-AC02, RFC-DRAFT-0001-AC03.

**Verify** — Use an existing alias and proposed name on a cards-only input, a full plan and a legacy input. Compare the selected source before and after restart. Corrupt a supplied plan and inject a name collision. Both must be diagnosed.

**Back out** — Remove only the new entry points. Original commands and adopted grouping must still resolve.
