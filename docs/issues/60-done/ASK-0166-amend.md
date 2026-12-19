---
schema: "implement-rfc.card.v1"
id: "ASK-0166"
title: "Reconcile a finding without expanding active scope"
status: "Done"
rfcs: ["RFC-ASK-0027"]
depends_on: ["ASK-0164","ASK-0165"]
metadata: {"criterion_coverage":["RFC-ASK-0027-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0027-AC04","outcome":"pass","revision":"b3d728cb7c7d7c6595c7e9071a316b0811bcbf2e","evidence":{"kind":"observation","detail":"test_followup claimed an adopted issue and filed an independent origin-linked card without changing its binding. Adaptive and public milestone tests checked carried work, exit conflicts, pending candidates and stale returns."}}]
---

# Reconcile a finding without expanding active scope

[Start with one issue and keep the authored plan](../../rfcs/RFC-ASK-0027-issue-first.md#acceptance) · [compatible-intake](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#compatible-intake) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own follow-up linking and the diff of old versus proposed obligations, including open human decisions. Keep amendment publication separate from observation.

**Required criteria** — RFC-ASK-0027-AC04.

**Verify** — File an independent follow-up from a claimed issue, then compare a future-only regrouping with an exit change. Inspect unchanged evidence, preserved pending work and rejection of an outdated return.

**Back out** — Retain the last accepted plan and the proposed diff as separate records. Resume unchanged work only.
