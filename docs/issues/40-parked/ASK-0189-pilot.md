---
schema: "implement-rfc.card.v1"
id: "ASK-0189"
title: "Demonstrate a two-worker handoff without chat"
status: "Parked"
rfcs: ["RFC-ASK-0033"]
depends_on: ["ASK-0164","ASK-0168","ASK-0169","ASK-0170","ASK-0173","ASK-0174"]
metadata: {"criterion_coverage":["RFC-ASK-0033-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
parked_on: "human-review"
acceptance: [{"criterion":"RFC-ASK-0033-AC01","outcome":"pending","revision":"5aaed4e4d57e74c299cd08f82bd14198158302ed","evidence":{"kind":"observation","detail":"Two real processes completed the allocation, race and reassignment checks. Offline candidate prepared at sequence 7. Human handback and post-review gate comparison are pending. See plan CONTINUATION.md."}}]
---

# Demonstrate a two-worker handoff without chat

[Qualify the toolkit in stages and preserve a way back](../../rfcs/RFC-ASK-0033-adoption.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the first cross-tool acceptance run, including the two real session identities, human action and fresh reader. Avoid bringing in the preset, history service or UI.

**Required criteria** — RFC-ASK-0033-AC01.

**Verify** — Follow the [pilot script](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#two-worktrees). Capture the actual operation and evidence references in order. Preserve failed or pending steps and compare the main ref and status before and after.

**Back out** — Stop the isolated endpoint after exporting the fixture receipts. Keep local edits and pending decisions. Leave any real tracker untouched.
