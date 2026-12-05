---
schema: "implement-rfc.card.v1"
id: "ASK-0149"
title: "Add the shared acquire-audio skill and set it up in AITO and Athens"
status: "Done"
rfcs: ["RFC-ASK-0023"]
depends_on: []
closeout_for: ["RFC-ASK-0023"]
metadata: {"requested_on":"2026-12-05","strategy":"direct"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"command","detail":"Registered in mask-source.json and README; MASK passive validation of the committed revision (disposable home, local bare remote) reported 8 files and no warnings; documentation gate and portable-source check passed. Two implement-rfc test failures reproduce on a clean ec1e3fe checkout and are pre-existing; all later driver entries including acquire-audio and the privacy check passed."}},{"criterion":"AC02","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"observation","detail":"Privacy check green on the package and red on a planted consumer name and mount path; uncommitted closeout term scan found one cue name, fixed in 79b0c27, rescan clean apart from owner-approved provider examples."}},{"criterion":"AC03","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"observation","detail":"Step, gate and rights mapping for both sources reported to the owner with no unmapped row; tabletop findings for both consumers applied."}},{"criterion":"AC04","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"command","detail":"17 helper tests passed, including every refusal the criterion names and FFmpeg media/rebuild checks."}},{"criterion":"AC05","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"observation","detail":"AITO mask status healthy at 79b0c27 for Claude and Codex; links resolve to the shared payload; former paths untracked; project context tracked; unrelated edits preserved; consumer commits c3eb9ba66b and e4aecdf4fd unpushed."}},{"criterion":"AC06","outcome":"pass","revision":"79b0c27c516fad2c6c13b1d1d4919a0f7b8f6620","evidence":{"kind":"observation","detail":"Athens mask status healthy at 79b0c27 for Claude and Codex; helper runs through the link; project context tracked; no change under docs/rfcs, docs/issues or audio; consumer commits e50a5f4 and c81e407 unpushed."}}]
---

# Add the shared acquire-audio skill and set it up in AITO and Athens

RFC_BASE_SHA: ec1e3feaf989de006206a6c8229fe3dd0c1c8f1d

Planned local card: ASK-0149. Verify RFC-ASK-0023 AC01–AC06. Own
`skills/acquire-audio/`, its registration in `mask-source.json`, `README.md`,
`scripts/run_tests.py`, `docs/development/skill-provenance.md`, the privacy
check outside the package, and the consumer setup the RFC names. Execution
strategy: direct (primary session; the pre-implementation critical review ran
on the draft at the owner's request).

## Verification and execution record

Product commits: `2788301` (package, registration, privacy check) and `79b0c27`
(neutral cue name in the retention example, found by the closeout scan). Both
were pushed to `origin/main` under the owner's 2026-12-05 authorization.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| AC01 | `mask-source.json` and README list the package; MASK passive validation of the committed revision in a disposable home and local bare remote reported 8 files, no warnings; documentation gate 23 RFCs/149 cards with zero violations; portable-source check valid. The driver's run stopped at two implement-rfc failures that reproduce on a clean checkout of `ec1e3fe` (pre-existing, untouched here); every later driver entry, including acquire-audio and the privacy check, then passed individually. | Pass | `79b0c27` |
| AC02 | `scripts/check_package_privacy.py` passes on the package and fails on a disposable copy with a planted consumer name and mount path. An uncommitted term-list scan of every line this work added found one consumer cue name in the package, fixed in `79b0c27`; the rescan found only the provider examples the owner approved (Q1). | Pass | `79b0c27` |
| AC03 | The step, gate and rights-rule mapping for both source packages was reported to the owner with no unmapped row. Two tabletop agents (one per consumer) drove the follow-up fixes. | Pass | `79b0c27` |
| AC04 | `skills/acquire-audio/tests`: 17 tests pass, including refusals for altered bytes, pointer disagreement, raw media blobs, rights-note and grant mismatches, verdict mismatch, a missing `platform` field, an escaping media root, Roblox out-of-profile delivery and unallowed hosting, and acceptance of the same delivery under a `null` platform; FFmpeg media and rebuild checks ran. | Pass | `79b0c27` |
| AC05 | AITO: `mask status --check` healthy, Claude and Codex deployed at `79b0c27`; both links resolve to the shared payload; `git ls-files` lists neither former path; project context tracked; three unrelated working-tree edits still uncommitted. Consumer commits `c3eb9ba66b`, `e4aecdf4fd`, not pushed. | Pass | `79b0c27` |
| AC06 | Athens: `mask status --check` healthy, Claude and Codex deployed at `79b0c27`; links resolve to the shared payload; `audio_selection.py measure --help` runs through the link; project context tracked; no change under `docs/rfcs`, `docs/issues` or `audio`. Consumer commits `e50a5f4`, `c81e407`, not pushed. | Pass | `79b0c27` |

Closeout review runtime: owner-requested Fable critical review of the draft
before implementation; implementation self-review plus Sonnet tabletops of
both consumer paths. The Athens RFC-ATH-0020 and ATH-0069 re-scoping is
handed to the owner; this card did not edit the Athens tracker.
