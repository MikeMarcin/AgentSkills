---
name: acquire-audio
description: Fill game or product sound/SFX cue lists from existing recordings, qualify rights, prepare cue auditions and verify Git LFS retained or Roblox/platform-bound audio.
---

# Acquire audio

Read the consumer's `.mask/skill-config/acquire-audio/project.md` for libraries,
rights records, search tools, retention mode, media root, listening location,
delivery platform and owners. If absent, inspect the project and obtain missing
library and rights facts before searching. Keep mounts, accounts, machine paths
and catalog caches out of durable records. Use library-relative locators.

Use the installed `scripts/audio_selection.py` with Python 3.11+. Measurement
and rendering use FFmpeg and FFprobe. Repository verification uses Git.

## Select and freeze

1. Derive one row per requested cue from the brief, owner decisions and event
   code. Record ID, trigger and owner, listener, perceptible distinction,
   duration, loop behavior, mix priority, budget and gameplay fallback.
   Resolve consequential gaps. Cues can share a recording.
2. Search verified local catalog snapshots first. Without a catalog, bound
   the listing to a named provider and pack. Record queries, generation or
   date, results and gaps. Label external sources separately. Provider
   acquisition and terms acceptance belong to the operator.
3. Shortlist two or three when available. Open only those originals, unchanged.
   Check [rights](references/rights.md) for each edition before copying, sharing
   or uploading. Unknown or denied rights block the affected use.
4. Record provider, locator, catalog item and generation, rights disposition,
   SHA-256, byte count and complete `measure FILE` output. Mark below-gate
   loudness unmeasurable, retaining peak, duration and listening evidence.
   Use frames for loop boundaries.

For **external originals**, provide a selection script whose `--verify` reopens
the catalog, rehashes, fully decodes and remeasures the sources and compares
the frozen manifest byte for byte. Run it fresh. For **repository retention**,
follow [LFS, receipts and fresh-checkout verification](references/repository-retention.md).

## Audition and adopt

Level-match the frozen alternatives by static gain. Record trims, gain, channel
conversion, resampling and ramps. When editing or mixing, read
[render recipes](references/recipes.md) for `pcm16-v1` and `layers-v1` with
`render SOURCE... RECIPE.json NEW_OUTPUT.wav`.
Keep a listening README with cue, candidates, rights, measurements and gaps.
Check clicks, silence, repetition, small speakers and at least three loop wraps.

In `attended-review`, put **all alternatives for one cue on one multiple-choice
question**: a v3 `decision` with ordered audio `media`, matching unique
`options` and labeled waveforms mapping each label to its heard digest.
Separate different cues; a lone clip uses `audio`. Resolve `attended-review`
by skill name and use its `examples/cue_audition.py` when available; if
unavailable, prepare a local listening directory with the listening README.

Ask for one winner or Reject all. Clarify multiple picks before adopting one.
Only selected clips qualify. If six choices or the media budget would be
exceeded, agree on a shortlist before publishing. For mouth-made examples
use a microphone-capable legacy review and listen to the attached WAV as
creative feedback. It grants no approval or reuse rights.

Bind the human decision to exact source and heard digests. Changed audio,
gain, rate or edits need a new listen. Preserve rejection reasons and version
replacements. Retain only rights-cleared, approved deliveries. Pending in-context
listening at intended gain blocks binding. For Roblox, follow the
[platform checks](references/roblox.md) before import or binding. Commits,
pushes and uploads each require authorization.

Report filled and open cues, digests, rights, verdicts, replacements, checks,
unheard material, bindings and remaining owner actions.
