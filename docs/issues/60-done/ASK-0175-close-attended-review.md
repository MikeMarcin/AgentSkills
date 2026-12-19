---
schema: "implement-rfc.card.v1"
id: "ASK-0175"
title: "Close RFC-ASK-0029 against the reviewed evidence"
status: "Done"
rfcs: ["RFC-ASK-0029"]
depends_on: ["ASK-0173","ASK-0174"]
closeout_for: ["RFC-ASK-0029"]
metadata: {"criterion_coverage":["RFC-ASK-0029-AC01","RFC-ASK-0029-AC02","RFC-ASK-0029-AC03","RFC-ASK-0029-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0029-AC01","outcome":"pass","revision":"a4c66e260a22a494c6ac0cba5075f88fef0bbabd","evidence":{"kind":"observation","detail":"Native reader and human handback at sequence 10, one accepted recovery rule, timestamp left pending. See PILOT.md and test_review_inbox."}},{"criterion":"RFC-ASK-0029-AC02","outcome":"pass","revision":"a4c66e260a22a494c6ac0cba5075f88fef0bbabd","evidence":{"kind":"observation","detail":"Native reader and human handback at sequence 10, one accepted recovery rule, timestamp left pending. See PILOT.md and test_review_inbox."}},{"criterion":"RFC-ASK-0029-AC03","outcome":"pass","revision":"a4c66e260a22a494c6ac0cba5075f88fef0bbabd","evidence":{"kind":"observation","detail":"Native reader and human handback at sequence 10, one accepted recovery rule, timestamp left pending. See PILOT.md and test_review_inbox."}},{"criterion":"RFC-ASK-0029-AC04","outcome":"pass","revision":"a4c66e260a22a494c6ac0cba5075f88fef0bbabd","evidence":{"kind":"observation","detail":"Native reader and human handback at sequence 10, one accepted recovery rule, timestamp left pending. See PILOT.md and test_review_inbox."}}]
---

# Close RFC-ASK-0029 against the reviewed evidence

[Bring exact revisions to a human and recover the decision](../../rfcs/RFC-ASK-0029-attended-review.md#acceptance) · [two-workers](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#two-workers) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Run the standalone case without a project tracker, then inspect one genuine handback through the existing reader. Record unresolved human decisions separately from delivery success.

RFC_BASE_SHA: 533cae4ff958eea6b6a6938b467a239c661e303c

The authorized execution owner records the real pre-implementation baseline before changes. The dependencies above are the planned implementation cards. Check each requirement against its exact revision and retain unresolved human, native or external obligations. A draft check cannot satisfy these rows.

| Criterion | Primary card | Required observation | Outcome | Evidence and implementation revision |
|---|---|---|---|---|
| RFC-ASK-0029-AC01 | ASK-0173 | From a standalone checkout publish one decision twice and a new revision once. A person receives one actionable request per revision. Unavailable delivery remains pending. No tracker or chat polling is needed. | Passed | Deduplicated the real local request, checked unavailable delivery and separate corrected request in test_review_inbox (cfeffc938d2ab7475850d8c8593686898b9a9b67) |
| RFC-ASK-0029-AC02 | ASK-0173 | Decide one of two candidates and pause. Reject a stale decision, keep the other pending, preserve a correction and verify the reviewed bytes even when the work is uncommitted. | Passed | Original working bytes accepted, time pending at sequence 10, test_replacement_does_not_inherit_approval preserved prior verdict (cfeffc938d2ab7475850d8c8593686898b9a9b67) |
| RFC-ASK-0029-AC03 | ASK-0174 | Freeze and deliver the exact snapshot. Drop the acknowledgement, retry after restart and read one equivalent result through the supported history reader. A conflicting destination remains unchanged. | Passed | Lost acknowledgement after destination write, restarted and delivered twice to one verified archive (cfeffc938d2ab7475850d8c8593686898b9a9b67) |
| RFC-ASK-0029-AC04 | ASK-0174 | Search by topic from a new session with no card or chat. Find the unlanded result, its superseded predecessor and actual evidence. A different project's user cannot see them. No inferred landing appears. | Passed | Fresh topic search found accepted working text, landing unknown, wrong recipient refused. Separate correction preserved earlier text (cfeffc938d2ab7475850d8c8593686898b9a9b67) |

Keep the RFC open if any required observation is missing. Record integration identity and any remaining follow-ups in the live closeout only.

## Execution record

Closeout review runtime: direct primary self-review. No independent reviewer or host loading claim.

Local main integrated the complete pack at `0ced9ea6248ad84a0d5cbd8ad30c6365a1689a9b`. The [partial handback](../../rfcs/plans/spec-driven-development-toolkit/PILOT.md) leaves timestamp pending. No deployment was approved.
