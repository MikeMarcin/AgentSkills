---
schema: "implement-rfc.card.v1"
id: "ASK-0165"
title: "Resume the same authored work under both command names"
status: "In Progress"
rfcs: ["RFC-ASK-0027"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0027-AC02","RFC-ASK-0027-AC03"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Resume the same authored work under both command names

[Start with one issue and keep the authored plan](../../rfcs/RFC-ASK-0027-issue-first.md#acceptance) · [compatible-intake](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#compatible-intake) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own skill discovery, compatible forwarding and plan intake. Read existing MASK declarations first. Reuse one implementation and one consumer context.

**Required criteria** — RFC-ASK-0027-AC02, RFC-ASK-0027-AC03.

**Verify** — Use an existing alias and proposed name on a cards-only input, a full plan and a legacy input. Compare the selected source before and after restart. Corrupt a supplied plan and inject a name collision. Both must be diagnosed.

**Back out** — Remove only the new entry points. Original commands and adopted grouping must still resolve.
