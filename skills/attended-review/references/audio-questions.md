# Audio questions and sound examples

## Audio questions (manifest version 2 and version 3 `kind: "audio"`)

Use the standard candidate model with `question_type: "audio"` (v2) or
`kind: "audio"` (v3) plus an `audio` object:
- **Required**: `url` (inline `data:audio/...`), `purpose`, `scope`.
- **Optional**: `variant`, `context`, `listen_for`, `reject_if`, and
  `comparison_group` (sequential navigation label only; no answer/protection
  semantics and does not bind identity).

Rules for audio clips and diagnostic previews:
- Include a waveform preview for every clip by default (add a spectrogram when
  judging frequency content, noise, pitch or timbre). Label axes and any
  excerpt clearly. **Note**: `examples/cue_audition.py` emits inline SVG
  waveforms (legacy Serve/offline only; hosted `--include-media` accepts only
  8-bit static PNGs).
- Preserve reviewed audio bytes exactly — preview generation never authorizes
  normalizing, trimming, re-encoding or installing dependencies.
- Embed producer-prepared previews in `media` as inline data URLs (they bind
  the fingerprint; provenance goes in `metadata`). Verify each image renders
  and matches its clip before publishing. If tooling is unavailable, note the
  missing preview concisely in visible text and proceed with the playable clip.
  Previews supplement listening and establish no verdict.
- Each `audio` candidate accepts or rejects one exact clip and cannot have
  selection `options` (for competing takes of one cue, group them as a v3
  `decision` per [cue auditions](question-authoring.md#cue-auditions)).
- Clip or purpose changes require `resume-development`, a new revision and
  re-preparation. Playback/decode errors record durable `playback-error` events
  without establishing an answer or proof of listening. See
  [portable examples](../examples/README.md) for a runnable mixed session.

## Sound examples (microphone feedback)

For a mouth-made sound example, use a **legacy** page on localhost or private
HTTPS — hosted collaboration does not support microphone attachments (offline
HTML works only in browsers permitting file microphone access).

The reviewer uses **Record a sound** (up to 15 seconds, emitted as inline
`data:audio/wav;base64,` mono PCM16 at 24 kHz), previews it, and clicks
**Attach sound** (no written note required). Removing a take clears it from
current feedback, though prior saves remain in session history and exports.

After intake, extract attachments using the same session arguments:

```sh
python3 scripts/attended_review.py --repo-root CHECKOUT sound-examples --output NEW_PRIVATE_DIRECTORY
```

Listen to the exported WAVs and verify `candidate`, `fingerprint` and
`feedback_id` before acting. Keep recordings private — they illustrate intent
only and confer no approval or permission to ship the recording.
