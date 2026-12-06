# Repository retention

In this mode a collaborator with a fresh clone and no library mount can fetch an
adopted recording, verify it and reproduce the approved delivery. The adopted
original and any distinct heard delivery are committed as Git LFS objects with a
per-cue receipt. Previews, rejected candidates and unqualified bytes stay in
operator scratch.

The project context names the **media root** (default `audio`). The helper fixes
the layout beneath it:

| Path under the media root | Contents |
|---|---|
| `sources/<source-sha256>.<ext>` | Unmodified bytes of one adopted original, content-addressed. |
| `renders/<delivery-sha256>.wav` | The exact heard delivery, when a distinct PCM render was made. An identity edit points to the source. |
| `rights/<note>.md` | The sanitized rights note. One note may cover several items when it names their pack edition, audience and use. |
| `records/<cue>-v<N>.json` | The receipt, for example `records/ui.confirm-v1.json`. A replacement takes the next version; a cue's first receipt is `v1`, even when it replaces unreceipted history. |

Reuse an existing object by digest. Before copying a new original format, add a
path-specific LFS rule and confirm it with
`git check-attr filter diff merge text -- <path>`. Never rename a container to
pass a format check. Copy only the exact source and distinct approved render, then
recheck digest and byte count. Stage the media, receipt and rights note together
by exact path; a commit or push needs its own authorization.

## Selecting and editing

Measure each shortlisted original and final delivery with `measure`. Use the
untouched original when it meets the delivery profile and sounds right.
Otherwise make a `pcm16-v1` edit: one source, mono or stereo, 48 kHz, a trim in
output sample frames, static gain in thousandths of a dB and linear endpoint
fades in frames. `tool_build` is the `meter_build` from `measure` on the
rendering installation, and `render` refuses another build:

```json
{"kind":"pcm16-v1","channels":1,"start_frame":0,"frames":12000,"fade_in":24,"fade_out":240,"gain_millidb":-3000,"tool_build":"<ffmpeg build signature>"}
```

Run `render SOURCE recipe.json NEW_OUTPUT.wav` to a fresh path, measure the
output and copy the same recipe into the receipt. An edit outside these recipes
needs a qualified reproducible recipe before adoption.

## Layered deliveries

A `layers-v1` recipe mixes 1–16 layers of retained sources into one delivery.
Each layer names its source by digest; one source may feed several layers. All
values are integers except `kind` and `tool_build`:

```json
{"kind":"layers-v1","channels":1,"frames":12000,"gain_millidb":-6000,"tool_build":"<ffmpeg build signature>",
 "layers":[{"source":"<sha256>","offset_frame":0,"start_frame":0,"frames":6000,"rate_ppm":1122462,
            "gain_millidb":0,"fade_in":96,"fade_out":480,"highpass_hz":0,"lowpass_hz":8000}]}
```

Each layer decodes its source's first audio stream at 48 kHz, folded to
`channels`. A `rate_ppm` other than 1,000,000 plays it at that rate, so pitch
and duration change together. The layer then takes `frames` frames from
`start_frame`, counted after the rate change, applies its optional high- and
low-pass filters (`0` means none; otherwise 20–20,000 Hz, high below low), gain
and linear fades, and starts at `offset_frame` in the output. The layers are
summed into `frames` of silence, the master `gain_millidb` applies, and the
result is written as 48 kHz PCM16 WAV.

Bounds: output `frames` 1 to 48,000 × 420 − 1; each layer ends within the
output (`offset_frame + frames ≤` output frames) with its fades inside its own
frames; `rate_ppm` 250,000–4,000,000; every gain −60,000 to 18,000 millidB.
`render` refuses a mix that reaches PCM16 full scale (lower a gain rather than
clip) and a layer whose span runs past the end of its source. Pass every source
the layers name: `render SOURCE_A SOURCE_B recipe.json NEW_OUTPUT.wav`.

Only linear processing is available: no compression, saturation, reverb,
time-stretching, envelopes beyond endpoint fades, or loops spanning layers. A
delivery made by another renderer is not verifiable here. To bring one under a
receipt, re-express it as a `layers-v1` recipe, render it, and approve the new
digest by listening.

**Synthesized layers.** The helper has no synthesizer. Render a procedurally
generated layer once, measure it and retain it under `sources/` as a team-owned
original whose rights note documents contributor rights. The note may record
the generator and its parameters as provenance; `verify` checks the retained
bytes, not the generator.

## Receipt

Use observed values. Leave a receipt in scratch while a grant or the verdict is
pending.

```json
{
  "cue": "<lowercase cue id>",
  "version": 1,
  "platform": "roblox",
  "provider": "<provider and pack>",
  "item": "<sanitized provider item>",
  "revision": "<pack edition or catalog generation>",
  "toolchain": "<reproducible tool release or build reference>",
  "source": {
    "path": "<media root>/sources/<digest>.<ext>",
    "sha256": "<digest>",
    "bytes": 0,
    "measurement": "<the complete object measure returned for this file>"
  },
  "delivery": "<an object of the same shape for the heard delivery>",
  "recipe": {"kind": "identity"},
  "rights": {
    "raw_repo": "allowed",
    "platform_host": "allowed",
    "note": "<media root>/rights/<note>.md",
    "note_sha256": "<sha256 of the committed note>"
  },
  "approval": {
    "verdict": "approved",
    "source_sha256": "<frozen original>",
    "heard_sha256": "<exact delivery heard>",
    "review_ref": "<nonpersonal review decision and date>"
  }
}
```

A `layers-v1` receipt replaces `source` with `sources`: a list of 1–16 objects
of the same shape, sorted by unique `sha256`, each also carrying non-empty
`provider`, `item` and `revision`. The top-level `provider`, `item` and
`revision` stay as a summary. Every listed source feeds at least one layer and
every layer names a listed source. Its approval replaces `source_sha256` with
`source_sha256s`, the same sorted digest list. The delivery is always a
distinct render. The one `rights` note covers every listed source, including
any team-owned synthesized stem. `identity` and `pcm16-v1` receipts keep the
shape above.

`platform` is required: `"roblox"` or `null`. With `"roblox"`, `platform_host`
must be `allowed` and the delivery must meet the import profile in
[Roblox](roblox.md). With `null`, neither applies. An identity recipe sets
`delivery` equal to the whole `source` object.

## Fresh-checkout verification

From a clean checkout at the selected commit, with Git LFS, no library mount and
no LFS cache shared with the author:

```sh
git lfs pull --include="<media root>/sources/*,<media root>/renders/*" --exclude=""
python3 <skill>/scripts/audio_selection.py verify <media root>/records/<cue>-v1.json \
  --repo . --ref HEAD --media-root <media root> --media --rebuild
```

`verify` reads the receipt and pointer blobs at the named commit, checks the
materialized sizes and digests, the rights grants and note digest, and that the
verdict covers these sources and the heard delivery. For a layered receipt it
checks every source; the platform profile applies to the delivery alone. `--media` re-decodes and
remeasures; `--rebuild` reconstructs the delivery and compares its digest. A
failure leaves any binding pending. Reviewers still interpret terms, listen and
check platform permission themselves.
