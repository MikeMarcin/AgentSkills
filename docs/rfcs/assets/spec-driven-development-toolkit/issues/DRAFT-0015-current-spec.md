---
schema: "implement-rfc.card.v1"
id: "DRAFT-0015"
title: "Review one standing contract in a normal change"
status: "Backlog"
rfcs: ["RFC-DRAFT-0004"]
depends_on: ["DRAFT-0014"]
metadata: {"criterion_coverage":["RFC-DRAFT-0004-AC04"]}
---

# Review one standing contract in a normal change

[Install AgentDocs in an unfamiliar repository](../rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) · [guidance](../MILESTONES.md#guidance) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own standing-spec registration and the review guidance for code, tests, Markdown and ADRs. Reuse existing documentation roots.

**Required criteria** — RFC-DRAFT-0004-AC04.

**Verify** — Compare two revisions of one behavior, inspect the branch diff and read the rationale separately. Confirm a pure refactor can explain why no contract changed.

**Back out** — Revert the disputed change as an ordinary reviewed diff. Keep the rationale and prior history reachable.
