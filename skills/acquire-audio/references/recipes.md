# Render recipes (`pcm16-v1` and `layers-v1`)

Measure each shortlisted original and final delivery with `measure`. Use the
untouched original (`{"kind": "identity"}`) when it meets the delivery profile
and sounds right. Otherwise render to a fresh path with `audio_selection.py
render SOURCE... RECIPE.json NEW_OUTPUT.wav`, measure the output and record the
same recipe in the receipt. `tool_build` must match `meter_build` from `measure`
on the rendering installation (`render` refuses another build).

## Single-source edit (`pcm16-v1`)

One source, mono or stereo, 48 kHz, trimmed in output sample frames, static
gain in thousandths of a dB, and linear endpoint fades in frames:

```json
{"kind":"pcm16-v1","channels":1,"start_frame":0,"frames":12000,"fade_in":24,"fade_out":240,"gain_millidb":-3000,"tool_build":"<ffmpeg build signature>"}
```

An edit outside these recipes needs a qualified reproducible recipe before
adoption.

## Layered deliveries (`layers-v1`)

Mixes 1–16 layers of retained sources into one 48 kHz PCM16 WAV delivery. Each
layer names its source by SHA-256 digest (one source may feed several layers);
all numeric fields are integers:

```json
{"kind":"layers-v1","channels":1,"frames":12000,"gain_millidb":-6000,"tool_build":"<ffmpeg build signature>",
 "layers":[{"source":"<sha256>","offset_frame":0,"start_frame":0,"frames":6000,"rate_ppm":1122462,
            "gain_millidb":0,"fade_in":96,"fade_out":480,"highpass_hz":0,"lowpass_hz":8000}]}
```

Each layer decodes its source's first audio stream at 48 kHz (folded to
`channels`), applies `rate_ppm` (changing pitch and duration together when
`!= 1,000,000`), slices `frames` starting at post-rate `start_frame`, applies
optional high/low-pass filters (`0` disables; otherwise 20–20,000 Hz with high
< low), gain and linear fades, and sums at `offset_frame` before applying
master `gain_millidb`. Pass every referenced source to `render`.

- **Bounds**: output `frames` 1 to 48,000 × 420 − 1; `offset_frame + frames <=`
  output frames; fades within layer `frames`; `rate_ppm` 250,000–4,000,000;
  gains −60,000 to 18,000 millidB. `render` refuses clipping (PCM16 full scale)
  and spans past source end.
- **Linear only**: no compression, saturation, reverb, time-stretching,
  multi-point envelopes or cross-layer loops. To bring another renderer's
  output under a receipt, re-express it as `layers-v1`, render it and approve
  the new digest by listening.
- **Synthesized stems**: the helper has no synthesizer. Render a procedurally
  generated stem once, measure it and retain it under `sources/` with a rights
  note documenting contributor rights (`verify` checks retained bytes, not the
  generator).
