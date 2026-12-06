---
schema: "implement-rfc.card.v1"
id: "ASK-0150"
title: "Add the layers-v1 recipe and multi-source receipt to acquire-audio"
status: "Done"
rfcs: ["RFC-ASK-0024"]
depends_on: []
closeout_for: ["RFC-ASK-0024"]
metadata: {"requested_on":"2026-12-05","strategy":"coordinator-implementer"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"ab311bbc93c2b47627ba356caafed46029971b99","evidence":{"kind":"command","detail":"Real Git LFS fixture (local bare remote, fresh clone with its own LFS store, git lfs pull): layers-v1 receipt with two 44.1 kHz sources, one feeding two layers and one a retained team-owned synthesized stem, rendered through the CLI; verify --media --rebuild passed and reproduced delivery 640e1451 under FFmpeg 9.0.2's recorded build. Unit test test_layered_fresh_clone_media_and_rebuild also passes."}},{"criterion":"AC02","outcome":"pass","revision":"ab311bbc93c2b47627ba356caafed46029971b99","evidence":{"kind":"command","detail":"LayeredVerifyTests and media tests refuse altered source bytes, pointer disagreement, measurement disagreement (identity and re-measure), an unlisted layer source, an unused listed source, source_sha256s mismatch, unsorted sources, layer bounds and output overrun, and a differing rebuild."}},{"criterion":"AC03","outcome":"pass","revision":"ab311bbc93c2b47627ba356caafed46029971b99","evidence":{"kind":"command","detail":"render_new refuses a full-scale summed mix and a mismatched tool_build (also past-source and missing-source layers). The pre-change test file from d8ee047 passes 17/17 against the new helper; the pcm16-v1 filter chain is byte-identical."}},{"criterion":"AC04","outcome":"pass","revision":"ab311bbc93c2b47627ba356caafed46029971b99","evidence":{"kind":"command","detail":"repository-retention.md documents the recipe, multi-source receipt and synthesized-stem rule; SKILL.md names layers-v1. scripts/run_tests.py passed all suites (acquire-audio 35 tests); verify_documentation 24 RFCs/150 cards 0 violations; portable source valid; package privacy 0 findings."}}]
---

# Add the layers-v1 recipe and multi-source receipt to acquire-audio

RFC_BASE_SHA: ba40c97a4bf9badf56d344386bf6a25aa9bdf104

Planned local card: ASK-0150. Verify RFC-ASK-0024 AC01–AC04. Own
`skills/acquire-audio/` (helper, tests, `SKILL.md`, `references/`). Execution
strategy: coordinator-implementer (one rfc-implementer milestone). Owner
answered Q1–Q3 on 2026-12-05, recorded in the RFC as resolved amendments.

## Verification and execution record

Product commit: `ab311bb` (helper, tests, `SKILL.md`, retention reference). Not
pushed. Toolchain: FFmpeg 9.0.2 (Homebrew, macOS arm64), git-lfs 3.8.1,
Python 3.15.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| AC01 | Disposable real-LFS fixture: author repo, local bare remote, `GIT_LFS_SKIP_SMUDGE=1` fresh clone with its own LFS store, `git lfs pull`, then `audio_selection.py verify audio/records/ui.layered-v1.json --media --rebuild`. Two 44.1 kHz sources (a library-style tone used by two layers, one pitched by `rate_ppm` 1,122,462; a seeded synthesized stem retained as a team-owned source); rendered via `render SOURCE_A SOURCE_B recipe.json OUT`. Verify passed, rebuilt digest `640e1451…` matched. Unit test `test_layered_fresh_clone_media_and_rebuild` repeats it with a fresh `git clone`. | Pass | `ab311bb` |
| AC02 | `LayeredVerifyTests`, `LayeredRecipeTests` and the layered media tests refuse every listed case: source bytes, pointer and measurement disagreement (receipt and `--media` re-measure); unlisted layer source; unused listed source; `source_sha256s` reversed, short or paired with `source_sha256`; layer bounds (offset, length, fades, rate, gain, filters) and output overrun; differing rebuild. | Pass | `ab311bb` |
| AC03 | `test_layered_render_refusals`: full-scale summed mix and mismatched `tool_build` refused (plus past-source and missing-source layers). The committed pre-change test file run against the new helper: 17/17 pass. | Pass | `ab311bb` |
| AC04 | Docs updated as above; `scripts/run_tests.py` passed every suite (implement-rfc 469, remote-station 281, attended-review 79, acquire-audio 35, others OK) and the privacy check (0 findings); `verify_documentation.py` 24 RFCs/150 cards, 0 violations; `validate_portable_agents.py --source-only` valid. | Pass | `ab311bb` |

Render semantics were also checked numerically: a unit-gain layer reproduces
the source samples exactly, `rate_ppm` 2,000,000 doubles the measured pitch,
offsets leave exact silence, and `start_frame` counts after the rate change
with an exact end-of-source boundary. Rate changes use the nearest integer
relabel rate (at most about 42 ppm off), deterministic per build.

The driver ran on a working tree that also held unrelated uncommitted
`skills/clang-split-refactor/` edits, left untouched; that suite passed too.

Closeout review runtime: implementer self-review only (rfc-implementer,
claude-opus-5-5); no independent review was requested.
