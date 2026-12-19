---
schema: "implement-rfc.card.v1"
id: "ASK-0189"
title: "Demonstrate a two-worker handoff without chat"
status: "Done"
rfcs: ["RFC-ASK-0033"]
depends_on: ["ASK-0164","ASK-0168","ASK-0169","ASK-0170","ASK-0173","ASK-0174"]
metadata: {"criterion_coverage":["RFC-ASK-0033-AC01"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0033-AC01","outcome":"pass","revision":"aa5d977a68b03d92cc1b20bb986ee0ea850fc600","evidence":{"kind":"observation","detail":"See PILOT.md. Human accepted the working recovery rule. C re-read the two gates. A claimed review-dependent work and B could not claim landing-dependent work. Fixture main unchanged."}}]
---

# Demonstrate a two-worker handoff without chat

[Qualify the toolkit in stages and preserve a way back](../../rfcs/RFC-ASK-0033-adoption.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the first cross-tool acceptance run, including the two real session identities, human action and fresh reader. Avoid bringing in the preset, history service or UI.

**Required criteria** — RFC-ASK-0033-AC01.

**Verify** — Follow the [pilot script](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#two-worktrees). Capture the actual operation and evidence references in order. Preserve failed or pending steps and compare the main ref and status before and after.

**Back out** — Stop the isolated endpoint after exporting the fixture receipts. Keep local edits and pending decisions. Leave any real tracker untouched.
