---
schema: "implement-rfc.card.v1"
id: "ASK-0178"
title: "Review one standing contract in a normal change"
status: "Done"
rfcs: ["RFC-ASK-0030"]
depends_on: ["ASK-0177"]
metadata: {"criterion_coverage":["RFC-ASK-0030-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0030-AC04","outcome":"pass","revision":"5d91e6f66513f789f3b79fed44be0da22ff1df65","evidence":{"kind":"observation","detail":"test_guidance.test_contract_diff inspected the four-file proposal diff, executed both fixture checks, recovered distinct old/new limits via --rev and read the linked ADR."}}]
---

# Review one standing contract in a normal change

[Install AgentDocs in an unfamiliar repository](../../rfcs/RFC-ASK-0030-agentdocs.md#acceptance) · [guidance](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#guidance) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own standing-spec registration and the review guidance for code, tests, Markdown and ADRs. Reuse existing documentation roots.

**Required criteria** — RFC-ASK-0030-AC04.

**Verify** — Compare two revisions of one behavior, inspect the branch diff and read the rationale separately. Confirm a pure refactor can explain why no contract changed.

**Back out** — Revert the disputed change as an ordinary reviewed diff. Keep the rationale and prior history reachable.
