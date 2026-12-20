---
schema: "implement-rfc.card.v1"
id: "ASK-0207"
title: "Close the portable acquisition and refinement contract"
status: "Done"
rfcs: ["RFC-ASK-0035"]
depends_on: ["ASK-0202","ASK-0203","ASK-0204","ASK-0205","ASK-0206"]
closeout_for: ["RFC-ASK-0035"]
metadata: {"covers":["AC01","AC02","AC03","AC04","AC05"],"milestone_plan":{"id":"agentskills-refine-animation-v1","path":"docs/rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0035-AC01","outcome":"pass","revision":"6572f07539f74140c42ddf720d4eae7dc7c553d0","evidence":{"kind":"observation","detail":"Disposable MASK validation and linked discovery passed in two consumers. A missing profile refused without fallback."}},{"criterion":"RFC-ASK-0035-AC02","outcome":"pass","revision":"6572f07539f74140c42ddf720d4eae7dc7c553d0","evidence":{"kind":"observation","detail":"Both schema copies and all four records validated. Listing and adapter ordering matched across reversed inputs and malformed records refused."}},{"criterion":"RFC-ASK-0035-AC03","outcome":"pass","revision":"6572f07539f74140c42ddf720d4eae7dc7c553d0","evidence":{"kind":"observation","detail":"Exact original staging and replay passed. Missing, expired and denied grants prevented reads. A proxy or changed bytes left the last valid file intact."}},{"criterion":"RFC-ASK-0035-AC04","outcome":"pass","revision":"6572f07539f74140c42ddf720d4eae7dc7c553d0","evidence":{"kind":"observation","detail":"Two rebuilds per rig matched. A changed rest pose invalidated the map and the tripod used explicit hand-authored beats."}},{"criterion":"RFC-ASK-0035-AC05","outcome":"pass","revision":"6572f07539f74140c42ddf720d4eae7dc7c553d0","evidence":{"kind":"observation","detail":"Normal and quarter-speed pairs passed. The 30 mm slide and two-sample delay failed independently. Stale synthetic verdicts and tier reuse were rejected."}}]
---

# Close the portable acquisition and refinement contract

## Scope and acceptance

[RFC-ASK-0035](../../rfcs/RFC-ASK-0035-portable-motion.md#acceptance) · AC01, AC02, AC03, AC04, AC05 · [Working detail](../../rfcs/assets/agentskills-refine-animation-v1/design/SYNTHETIC-COURSE.md) · [Plan](../../rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json)

Own only the local RFC closeout and the handoff identity. No consumer tracker edits or publication.

## Verification

Reconcile every acceptance row against actual check, outcome and implementation revision. Verify package discovery, both consumer fixtures and the documentation gate on the authorized checkout. Preserve unsupported host obligations.

## Evidence to return

Record the real baseline and criterion evidence only during authorized execution. The integrator confirms terminal status.

At authorized execution record the live pre-implementation baseline, linked cards and a row for every criterion with the check, outcome, evidence and implementation revision. Keep partial and skipped work visible.

## Execution record

RFC_BASE_SHA: 55df8521b427327e28de675871207eb1d0f7e8ac

Planned cards: ASK-0202, ASK-0203, ASK-0204, ASK-0205, ASK-0206, ASK-0207.

| Criterion | Check | Outcome | Revision |
|---|---|---|---|
| RFC-ASK-0035-AC01 | ASK-0202 · MASK skill validate, selected imports and linked profile tests | Pass on main. Both independent packages resolved through two installs. Missing context refused. | c20c7df6ac6bbbe6dfaf0c06c9e82df29b574909 |
| RFC-ASK-0035-AC02 | ASK-0203 · test_exchange.py and sync_animation.py | Pass on main. Both validators agreed on four records and file and callback order. Malformed, partial, stale and ambiguous inputs stayed distinct. | e9ceed5c3afdd27f0c1a44d334d368b5a990029c |
| RFC-ASK-0035-AC03 | ASK-0204 · test_stage.py and the course refusal matrix | Pass on main. One permitted original remained pending. Denials prevented reads and tampering installed no replacement. | 09d402f1e3d664d020275480c134c855abe9483a |
| RFC-ASK-0035-AC04 | ASK-0205 · test_edit.py and two fresh replays per rig | Pass on main. Zero normalized delta. The shorter arm reached after a shoulder adjustment. The tripod required authored beats. | affb67a1f5d99475c75f40659aa600863585518f |
| RFC-ASK-0035-AC05 | ASK-0206 · test_review.py, animation_course.py and installed course | Pass on main. Drift and delay isolated. All APNG frames and durations matched. Changed review inputs refused reuse. | 94899a295e1ffec44a0747938545e59ca2a014d4 |

## Portable handoff

The owner authorized landing both skills and pushing all of main, including
the retained proposal and earlier history. Merge `6572f07539f74140c42ddf720d4eae7dc7c553d0`
integrated candidate `98794294320ccefa7c4945c7ce3371a675e187c1`.
The 44 implementation files matched the branch exactly. Main retained its
issue and RFC records. The review below covers the portable synthetic
exercise. It grants no rights to third-party material or consumer deployment.

- Contract `animation-exchange/1.0`, exact schema SHA-256 `fbdd893767527070665871577b9ea25e6fbaee13bb045e59186e5780e4be92d8`.
- Acquisition package manifest SHA-256 `20b41b0b07939b150dbadf970e61d8f3251e1015c48e2eaed8bac2a5445edc88`.
- Refinement package manifest SHA-256 `753cf0696f25f8057b1d86b4a2e9a96357be0b9a08c80269e02a5efc8b7d503a`.
- Shared synthetic original SHA-256 `9d0e40ef22e7f4b17f62e0cff5a103d4b93107982fb31ed6d4885baf058c0920`.
- Cedar export SHA-256 `618f77893d72f1773b446478c9d7a3cd755d2771fe7e56a22739b586485a1de7`.
- Reed export SHA-256 `fc8feca1759835f1b0263789bd9cd22429107c3884a780aac1c0e56d306233d6`.

The 25-sample course used 24 Hz, metres, Y up and Z forward. Both controls
slid 30 mm and reached at sample 14. The drift-only case hit at 12.
The late-only case had zero drift. Both corrections kept support and pad
error at 0 mm, hit at 12, settled by 22 and had zero horizontal root delta.
A changed map, revoked grant, substituted preview or false proof tier failed.
Each pending synthetic bundle reopened after its original root disappeared.
Neither a human verdict nor runtime proof was claimed.

## Reproduce the integrated checks

Use the development dependencies in CONTRIBUTING.md. From the checkout root run
`python3 -B -m unittest discover -s skills/acquire-animation/tests -v` and
`python3 -B -m unittest discover -s skills/refine-animation/tests -v` (9 and 3
tests passed), then `python3 -B scripts/animation_course.py --output artifacts/animation-course`
with a fresh destination. The first documented invocation found a missing
parent directory. Commit 9879429 fixed parent creation. The new run passed
and reuse of an existing directory refused. The report contains package,
receipt, review and output digests. The two APNG strips in each consumer
show synchronized control and correction at normal and quarter speed.
Receipt timestamps change on fresh acquisitions.

`python3 -B scripts/verify_selected_skill_imports.py --mask-program PATH_TO_MASK`
passed at 94899a2 and again at the integration revision with both installed
manifest digests above. Both skill-creator
validations, the 29-skill catalog check, 14 scorer tests, package privacy,
portable source validation and documentation checks passed on macOS.
Real host discovery, product editors, performer rights and deployment remain
outside the synthetic evidence.

## Integrated verification

Closeout review runtime: direct primary self-review, no delegated review.
The [direct strategy](../../rfcs/plans/agentskills-refine-animation-v1/strategy.json)
continued through both authored milestones. The first delivered a permitted
checkout under separate consumer profiles. The second reproduced both edits
and isolated the independent faults. Its earlier wait for main integration
ended with the merge above.

On the integrated revision the focused tests, offline course and disposable
MASK installs all passed. Schema and package digests, exported poses, decoded
comparison evidence, review fingerprints and rejection reasons matched the
branch run. The documentation gate reported 35 RFCs, 207 cards and zero
violations. No human preference or runtime proof was required for this scope.
