---
schema: "implement-rfc.card.v1"
id: "DRAFT-0013"
title: "Install and scaffold AgentDocs in an unrelated repository"
status: "Backlog"
rfcs: ["RFC-DRAFT-0004"]
depends_on: []
metadata: {"criterion_coverage":["RFC-DRAFT-0004-AC01"]}
---

# Install and scaffold AgentDocs in an unrelated repository

[Install AgentDocs in an unfamiliar repository](../rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) · [guidance](../MILESTONES.md#guidance) · [Canonical plan](../milestone-plan.json)

## Scope and acceptance

Own standalone packaging, root selection, minimal configuration and scaffold preview. Put consumer conventions behind a separately selected profile.

**Required criteria** — RFC-DRAFT-0004-AC01.

**Verify** — Install offline into two clean environments with different layouts. Compare tree listings before and after a guarded scaffold. Repeat with an existing edited instruction and no dependency extras.

**Back out** — Remove only unchanged files created by the scaffold using its change list. Leave authored edits untouched.
