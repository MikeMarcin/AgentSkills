---
schema: "implement-rfc.card.v1"
id: "ASK-0167"
title: "Close RFC-ASK-0027 against the reviewed evidence"
status: "Done"
rfcs: ["RFC-ASK-0027"]
depends_on: ["ASK-0164","ASK-0165","ASK-0166"]
closeout_for: ["RFC-ASK-0027"]
metadata: {"criterion_coverage":["RFC-ASK-0027-AC01","RFC-ASK-0027-AC02","RFC-ASK-0027-AC03","RFC-ASK-0027-AC04"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0027-AC01","outcome":"pass","revision":"96cd8151021048e20c088fb0c1ed37569b8667e9","evidence":{"kind":"observation","detail":"Reviewed all four rows against filing, name forwarding, remap and amendment tests. Existing RFC paths remained available without an alias."}},{"criterion":"RFC-ASK-0027-AC02","outcome":"pass","revision":"96cd8151021048e20c088fb0c1ed37569b8667e9","evidence":{"kind":"observation","detail":"Reviewed all four rows against filing, name forwarding, remap and amendment tests. Existing RFC paths remained available without an alias."}},{"criterion":"RFC-ASK-0027-AC03","outcome":"pass","revision":"96cd8151021048e20c088fb0c1ed37569b8667e9","evidence":{"kind":"observation","detail":"Reviewed all four rows against filing, name forwarding, remap and amendment tests. Existing RFC paths remained available without an alias."}},{"criterion":"RFC-ASK-0027-AC04","outcome":"pass","revision":"96cd8151021048e20c088fb0c1ed37569b8667e9","evidence":{"kind":"observation","detail":"Reviewed all four rows against filing, name forwarding, remap and amendment tests. Existing RFC paths remained available without an alias."}}]
---

# Close RFC-ASK-0027 against the reviewed evidence

[Start with one issue and keep the authored plan](../../rfcs/RFC-ASK-0027-issue-first.md#acceptance) · [compatible-intake](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#compatible-intake) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Replay the three intake cases from a clean session and compare the adopted plan with the original after reversing the typed mapping.

RFC_BASE_SHA: 533cae4ff958eea6b6a6938b467a239c661e303c

The authorized execution owner records the real pre-implementation baseline before changes. The dependencies above are the planned implementation cards. Check each requirement against its exact revision and retain unresolved human, native or external obligations. A draft check cannot satisfy these rows.

| Criterion | Primary card | Required observation | Outcome | Evidence and implementation revision |
|---|---|---|---|---|
| RFC-ASK-0027-AC01 | ASK-0164 | File and retrieve one independently testable card with empty relationships and no pack. A second project keeps its existing ID. Grouping or ungrouping changes no eligibility. | Passed | test_filing, isolated APP and LIB boards plus private PRS, stable filing IDs and neutral epic metadata (b881e0b3bb93302b846b5d2c165b92fe266d7f33) |
| RFC-ASK-0027-AC02 | ASK-0165 | Invoke both name pairs in an existing consumer. Compare the selected source, authority and continuation. The individual issue path creates no RFC and a name collision overwrites nothing. | Passed | test_spec_names and disposable MASK collision previews, both names select the original workflows (ac81c0214d7f009b41065999dcd821d29733eb4a) |
| RFC-ASK-0027-AC03 | ASK-0165 | Round-trip a sequenced bundle through a typed remap and restart. The same group, exits and unmet items return. A damaged or ambiguous supplied plan fails visibly without replacement. | Passed | test_spec_names, test_milestone_public and test_milestone_plan, typed restart, no replacement on ambiguity or damage (ac81c0214d7f009b41065999dcd821d29733eb4a) |
| RFC-ASK-0027-AC04 | ASK-0166 | Compare a newly discovered follow-up, an evidence-backed compatible refinement and a changed exit. Only an authorized revision changes bound work, and a stale candidate stays attached to its original obligation. | Passed | test_followup and adaptive/public milestone tests. Carried AC02, matched unchanged current work, refused stale return and changed exit (b3d728cb7c7d7c6595c7e9071a316b0811bcbf2e) |

Keep the RFC open if any required observation is missing. Record integration identity and any remaining follow-ups in the live closeout only.

## Execution record

Closeout review runtime: direct primary self-review. No independent reviewer or host loading claim.

Local main integrated the complete pack at `0ced9ea6248ad84a0d5cbd8ad30c6365a1689a9b`. See the [integrated checks](../../rfcs/plans/spec-driven-development-toolkit/CONTINUATION.md).
