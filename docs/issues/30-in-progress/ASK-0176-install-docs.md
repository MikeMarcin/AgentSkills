---
schema: "implement-rfc.card.v1"
id: "ASK-0176"
title: "Install and scaffold AgentDocs in an unrelated repository"
status: "In Progress"
rfcs: ["RFC-ASK-0030"]
depends_on: []
metadata: {"criterion_coverage":["RFC-ASK-0030-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Install and scaffold AgentDocs in an unrelated repository

[Install AgentDocs in an unfamiliar repository](../../rfcs/RFC-ASK-0030-agentdocs.md#acceptance) · [guidance](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#guidance) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own standalone packaging, root selection, minimal configuration and scaffold preview. Put consumer conventions behind a separately selected profile.

**Required criteria** — RFC-ASK-0030-AC01.

**Verify** — Install offline into two clean environments with different layouts. Compare tree listings before and after a guarded scaffold. Repeat with an existing edited instruction and no dependency extras.

**Back out** — Remove only unchanged files created by the scaffold using its change list. Leave authored edits untouched.
