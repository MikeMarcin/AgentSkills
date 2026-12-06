---
id: "RFC-DRAFT-0005"
title: "Layered multi-source deliveries in acquire-audio receipts"
status: "Proposed"
---

# Layered multi-source deliveries in acquire-audio receipts

Extends [RFC-ASK-0023](../RFC-ASK-0023-shared-acquire-audio.md) (Auto-Verified).
RFC-ASK-0023 stays unchanged; this RFC adds a recipe kind to the helper it
introduced and leaves its existing behavior and acceptance intact.

## Problem and grounded current behavior

In repository retention, a selection reaches a repository and a platform binding
only through a per-cue receipt that `audio_selection.py verify` accepts.
`verify` reads one `source` object, and `check_recipe` accepts exactly
`{"kind": "identity"}` or a `pcm16-v1` recipe: one source, one trim, static gain
and linear endpoint fades
([helper](../../../skills/acquire-audio/scripts/audio_selection.py),
`check_recipe`, `render`, `verify`). The approval binds a single
`source_sha256`.

Short game cues are often layered: several retained recordings placed at frame
offsets, each with its own trim, gain, fades, a playback-rate change that shifts
pitch, and a low- or high-pass filter, then summed under a master gain. Some
layers come from a procedural synthesizer rather than a library file. The
current receipt contract can express none of this, so such a delivery cannot be
retained or bound through the skill. A layered selection therefore has to be
reduced to one source, losing the approved sound, or kept outside the skill's
checks.

RFC-ASK-0023 already recorded that a consumer's committed aggregate of
multi-layer edits "cannot express or verify" under the receipt contract, and its
answer to Q2 kept that aggregate as unverified pre-receipt history. That consumer
now has approved layered cues it cannot receipt. Their renderer was never
committed, so no helper can reproduce those exact digests. Retroactive
verification of deliveries from another renderer is a non-goal. Bringing such a
cue under a receipt means re-expressing it as the recipe below, rendering it,
and approving the new digest by listening. A verdict covers only the digests
heard.

## Proposed behavior and boundaries

**Recipe `layers-v1`.** `check_recipe`, `render` and `verify` accept a third
kind. All values are integers except `kind` and `tool_build`:

```json
{
  "kind": "layers-v1",
  "channels": 1,
  "frames": 12000,
  "gain_millidb": -6000,
  "tool_build": "<ffmpeg build signature>",
  "layers": [
    {"source": "<sha256>", "offset_frame": 0, "start_frame": 0, "frames": 6000,
     "rate_ppm": 1122462, "gain_millidb": 0, "fade_in": 96, "fade_out": 480,
     "highpass_hz": 0, "lowpass_hz": 8000}
  ]
}
```

- Each layer decodes its source's first audio stream, resamples it to 48 kHz and
  folds it to `channels`, as `pcm16-v1` does. A `rate_ppm` other than 1,000,000
  plays the layer at that rate. Pitch and duration change together, with no
  time-stretch. The layer then takes `frames` output frames from `start_frame`,
  counted after the rate change, and applies its optional filters (0 means none;
  otherwise 20–20,000 Hz, with `highpass_hz` below `lowpass_hz`), gain and
  linear fades in frames. Finally it is placed at `offset_frame`.
- The renderer sums the layers into silence of `frames` length, applies the
  master `gain_millidb` and writes 48 kHz PCM16 WAV with the same bit-exact flags
  and `tool_build` gate as `pcm16-v1`.
- Bounds: 1–16 layers; output `frames` 1 to 48,000 × 420 − 1; each layer
  satisfies `offset_frame + frames ≤` the output frames, with its fades within
  its own frames. `rate_ppm` is 250,000–4,000,000 (two octaves each way). Each
  gain is −60,000 to 18,000 millidB.
- `render` refuses a result whose decoded samples reach PCM16 full scale, so a
  summed overload is never silently clipped. It also refuses a layer whose
  trimmed span runs past the end of its source.

**Receipt for `layers-v1`.** The receipt replaces `source` with `sources`, a list
of 1–16 source objects of the existing shape (`path`, `sha256`, `bytes`,
`measurement`), with unique digests sorted by `sha256`. Each entry also carries
non-empty `provider`, `item` and `revision`. The top-level `provider`, `item`
and `revision` remain required as a summary. Every listed source is used by at
least one layer, and every layer names a listed source. Each source is stored
content-addressed at `<media root>/sources/<sha256>.<ext>`, so a source shared
across cues or layers is retained once. The delivery is a distinct render under
`<media root>/renders/`. `approval.source_sha256` becomes
`approval.source_sha256s`, which must equal the sorted list of source digests.
Receipts with `identity` and `pcm16-v1` keep their current shape and checks.

`verify` applies its existing pointer, size, digest, measurement and rights
checks to every source. `--media` re-measures every source and the delivery, and
`--rebuild` renders from all sources and compares the delivery digest. The
platform import profile still applies to the delivery alone.

**Rights.** The single `rights` note must cover every source in the receipt; the
existing rule that one note may cover several items when it names their pack
edition, audience and use applies. Both grants remain per receipt.

**Synthesized layers.** The helper gets no synthesizer. A procedurally
generated layer is rendered once by its author, measured and retained as a
team-owned original under `sources/`, with a rights note documenting contributor
rights, as `references/rights.md` already allows for team-owned recordings. Its
generator and parameters may be recorded in the note as provenance; `verify`
checks the retained bytes, not the generator.

**Documentation.** `references/repository-retention.md` documents the recipe,
the multi-source receipt and the synthesized-stem rule. `SKILL.md` §5 names
`layers-v1` beside `pcm16-v1`. Under RFC-ASK-0023's privacy boundary, package
text and tests name no consumer, cue or holding.

**Out of scope.** Non-linear processing (compression, saturation, reverb, EQ
beyond the two filters), time-stretching, per-layer envelopes beyond endpoint
fades, loops spanning layers, and verification of deliveries made by any other
renderer.

**Open questions.** Each blocks the scope it names until the owner answers.

- **Q1: synthesized layers.** Retain the rendered layer as a team-owned source,
  as proposed, or add a deterministic synthesizer to the helper so `--rebuild`
  covers generation? Recommendation: retain the stem. A synthesizer widens the
  helper's contract for every consumer and makes floating-point determinism a
  cross-platform obligation. *Blocks:* the synthesized-layers rule and its
  documentation.
- **Q2: receipt shape.** Use the kind-dependent `sources` and
  `source_sha256s` fields as proposed, or move every receipt to `sources` with a
  compatibility reader for `source`? Recommendation: kind-dependent, so no
  existing receipt or consumer instruction changes. *Blocks:* the receipt
  schema, AC02 and AC03.
- **Q3: rights notes per receipt.** Keep one note covering every source, as
  proposed, or allow a list of notes so a library pack and a team-owned stem
  keep separate notes? Recommendation: one note now; a list is additive later.
  *Blocks:* the rights rule.

## Acceptance

- **AC01:** In a disposable Git fixture, a `layers-v1` receipt with at least two
  retained sources, one used by two layers, passes `verify --media --rebuild`
  from a fresh clone. The rebuilt delivery reproduces the committed digest
  under the recorded `tool_build`.
- **AC02:** `verify` refuses a `layers-v1` receipt in each of these cases: a
  source's bytes, pointer or measurement disagree; a layer names an unlisted
  source; a listed source is unused; `source_sha256s` differs from the source
  list; a layer exceeds its bounds or the output frames; or the rebuild differs.
- **AC03:** `render` refuses a `layers-v1` recipe whose summed output reaches
  full scale or whose `tool_build` differs from the installed FFmpeg. An
  `identity` or `pcm16-v1` receipt that passed before still passes unchanged.
- **AC04:** The package documents the recipe, the multi-source receipt and the
  synthesized-stem rule, and the documentation and privacy checks pass with the
  new tests run by `scripts/run_tests.py`.
