---
schema: "implement-rfc.card.v1"
id: "ASK-0187"
title: "Prove a record can leave the working tree and return intact"
status: "Done"
rfcs: ["RFC-ASK-0032"]
depends_on: ["ASK-0185","ASK-0186"]
metadata: {"criterion_coverage":["RFC-ASK-0032-AC05"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0032-AC05","outcome":"pass","revision":"83f889560ae2e7f385d6a08febc534a6de46f19b","evidence":{"kind":"observation","detail":"test_history.test_retirement verified clean second-client LFS fetch and external restore. Grace, broken incoming reference and source drift refused a patch. A separate fixture patch left a current control visible while ordinary search missed the retired phrase. Exact restore refused a later edit."}}]
---

# Prove a record can leave the working tree and return intact

[Curate guidance and retrieve sealed evidence](../../rfcs/RFC-ASK-0032-curator.md#acceptance) · [history](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#history) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own eligibility preview, grace, restore verification and a separate removal diff. Protect pending handbacks, unresolved links and later edits.

**Required criteria** — RFC-ASK-0032-AC05.

**Verify** — Use a disposable fixture and simulated grace clock. Force a partial fetch, edit one source and break a reference. Each must stop removal. Restore after a successful controlled retirement and compare paths and hashes. Check ordinary search before and after.

**Back out** — Recover into an empty destination first. Restore only unchanged or absent destinations through review. Do not overwrite a divergent file.
