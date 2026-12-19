---
schema: "implement-rfc.card.v1"
id: "DRAFT-0005"
title: "Resolve both intake paths to one stable Git locator"
status: "Backlog"
rfcs: ["RFC-DRAFT-0002"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0002-AC01","RFC-DRAFT-0002-AC02"]}
---

# Resolve both intake paths to one stable Git locator

[Coordinate workers without moving Markdown files](../rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) · [two-workers](../MILESTONES.md#two-workers) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own transactional mapping, retry receipts, publication and lookup. Use the existing portable intake and individual filing as clients. Provide a plain file or CLI fixture for each.

**Required criteria** — RFC-DRAFT-0002-AC01, RFC-DRAFT-0002-AC02.

**Verify** — Interrupt after reservation and before publication. Retry from a second session with different ZIP metadata while filing another card. Confirm disjoint IDs and a single committed map. Publish an unreadable ref, then correct it and verify the exact body from another worktree.

**Back out** — Disable new allocations. Retain pending reservations and their operation keys for reconciliation. Preserve every Git branch.
