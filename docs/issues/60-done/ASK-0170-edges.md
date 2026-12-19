---
schema: "implement-rfc.card.v1"
id: "ASK-0170"
title: "Release only dependents whose evidence is satisfied"
status: "Done"
rfcs: ["RFC-ASK-0028"]
depends_on: ["ASK-0169","ASK-0174"]
metadata: {"criterion_coverage":["RFC-ASK-0028-AC05"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0028-AC05","outcome":"pass","revision":"d9f371479958dc1fd67baeace13645a1edf5843e","evidence":{"kind":"observation","detail":"test_evidence exercised accepted then withdrawn native Hand Back, blocked an active finish and verified independent landing. test_shared_board.test_done_and_cycle held cycles and external gaps and released a legacy dependent only after Done."}}]
---

# Release only dependents whose evidence is satisfied

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own the optional adapter that verifies handback and landing receipts and the resulting eligibility calculation. Keep human decisions within review, Git access inside the repository integration and authority changes in the coordinator.

**Required criteria** — RFC-ASK-0028-AC05.

**Verify** — Drive the [evidence table](../../rfcs/assets/spec-driven-development-toolkit/PILOT.md#evidence-gates) through the public client. Withdraw a verdict, change a base and inject a cycle. Recheck after claim and before finish.

**Back out** — Disconnect the adapter and mark unresolved edges blocked. Preserve prior receipts and explicit legacy semantics.
