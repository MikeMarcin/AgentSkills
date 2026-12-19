---
schema: "implement-rfc.card.v1"
id: "ASK-0168"
title: "Resolve both intake paths to one stable Git locator"
status: "In Progress"
rfcs: ["RFC-ASK-0028"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0028-AC01","RFC-ASK-0028-AC02"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Resolve both intake paths to one stable Git locator

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own transactional mapping, retry receipts, publication and lookup. Use the existing portable intake and individual filing as clients. Provide a plain file or CLI fixture for each.

**Required criteria** — RFC-ASK-0028-AC01, RFC-ASK-0028-AC02.

**Verify** — Interrupt after reservation and before publication. Retry from a second session with different ZIP metadata while filing another card. Confirm disjoint IDs and a single committed map. Publish an unreadable ref, then correct it and verify the exact body from another worktree.

**Back out** — Disable new allocations. Retain pending reservations and their operation keys for reconciliation. Preserve every Git branch.
