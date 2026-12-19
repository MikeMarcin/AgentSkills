---
schema: "implement-rfc.card.v1"
id: "ASK-0172"
title: "Close RFC-ASK-0028 against the reviewed evidence"
status: "Done"
rfcs: ["RFC-ASK-0028"]
depends_on: ["ASK-0168","ASK-0169","ASK-0170","ASK-0171"]
closeout_for: ["RFC-ASK-0028"]
metadata: {"criterion_coverage":["RFC-ASK-0028-AC01","RFC-ASK-0028-AC02","RFC-ASK-0028-AC03","RFC-ASK-0028-AC04","RFC-ASK-0028-AC05","RFC-ASK-0028-AC06"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0028-AC01","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}},{"criterion":"RFC-ASK-0028-AC02","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}},{"criterion":"RFC-ASK-0028-AC03","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}},{"criterion":"RFC-ASK-0028-AC04","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}},{"criterion":"RFC-ASK-0028-AC05","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}},{"criterion":"RFC-ASK-0028-AC06","outcome":"pass","revision":"f07d6ad29cc1a6e49c378d7338a2dc3d2070c086","evidence":{"kind":"observation","detail":"Reviewed all six rows. Two-process claim, lookup, reassignment, lost delivery and gated writes verified. Isolated Git to SQLite to Git preserved IDs, pending reviews and blocked predicates. No deployment."}}]
---

# Close RFC-ASK-0028 against the reviewed evidence

[Coordinate workers without moving Markdown files](../../rfcs/RFC-ASK-0028-shared-state.md#acceptance) · [compatible-intake](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#compatible-intake) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Compare both sides of a lost response and the final authority after reverse export. Require actual evidence for each edge and all unclaimed reservations.

RFC_BASE_SHA: 533cae4ff958eea6b6a6938b467a239c661e303c

The authorized execution owner records the real pre-implementation baseline before changes. The dependencies above are the planned implementation cards. Check each requirement against its exact revision and retain unresolved human, native or external obligations. A draft check cannot satisfy these rows.

| Criterion | Primary card | Required observation | Outcome | Evidence and implementation revision |
|---|---|---|---|---|
| RFC-ASK-0028-AC01 | ASK-0168 | Race a pack retry with an ad hoc filing. One typed mapping survives lost responses, a restart and a second request key for the same pack. Changed bytes conflict and a rejected batch leaves no partial allocation. | Passed | test_intake, retry after restart, disjoint ad hoc ID and changed source conflict (aa0772831b39149d34697c5cc0de75f4eee0d6c8) |
| RFC-ASK-0028-AC02 | ASK-0168 | Use another worktree to find the exact unmerged Markdown by ID, then merge a branch edit at its stable path. An unavailable ref remains unclaimable. No status move or allocation changes main. | Passed | test_intake, another reader verified an unmerged body, unavailable ref refused, topic edit merged at same path (aa0772831b39149d34697c5cc0de75f4eee0d6c8) |
| RFC-ASK-0028-AC03 | ASK-0169 | Race two sessions on the same account. One wins. Replay the lost winning response after reassignment. It shows the original success and different current ownership. The old worker cannot alter the item. | Passed | test_sessions, distinct process sessions, one winner and old receipt with new owner after takeover (f1f7b9b7f0fb76901a1d49ff8703137279482abb) |
| RFC-ASK-0028-AC04 | ASK-0169 | Disconnect, edit locally, reconnect after a card revision change and try to finish with the stale binding. Observe no shared transition, fallback allocator or discarded local work. | Passed | test_sessions, offline edits preserved, stale revision and epoch refused (f1f7b9b7f0fb76901a1d49ff8703137279482abb) |
| RFC-ASK-0028-AC05 | ASK-0170 | Compare accepted review, landing and existing Done edges for one prerequisite. Missing evidence, a superseded candidate, a cycle and an unverified cross-project receipt each hold affected dependents. | Passed | test_gates and test_done_and_cycle, native review withdrawal even after completion, landing, legacy Done, cycle and missing external evidence (0d78661efc98862f38dbbbd520c6fd14c64d2749) |
| RFC-ASK-0028-AC06 | ASK-0171 | Rehearse opt-in and rollback from an older board including reservations, unfinished reviews and claims. One writer survives, IDs stay unique and all workflow state is accounted for. | Passed | test_legacy_rehearsal.Switch verified single writer, retained original receipts and pending reviews through backup, restore and reverse Git export. Stale epoch refused (c9557fa2cd6f29f9fe3f09db4e1837c990b2eb8f) |

Keep the RFC open if any required observation is missing. Record integration identity and any remaining follow-ups in the live closeout only.

## Execution record

Closeout review runtime: direct primary self-review. No independent reviewer or host loading claim.

Local main integrated the complete pack at `0ced9ea6248ad84a0d5cbd8ad30c6365a1689a9b`. The [switch and restore](../../rfcs/plans/spec-driven-development-toolkit/PLACEMENT.md) used disposable fixtures only.
