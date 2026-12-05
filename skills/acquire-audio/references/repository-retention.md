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
| `records/<cue>-v<N>.json` | The receipt, for example `records/yard.reject-v1.json`. A replacement takes the next version; a cue's first receipt is `v1`, even when it replaces unreceipted history. |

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
output and copy the same recipe into the receipt. An edit outside this recipe
needs a qualified reproducible recipe before adoption.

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
verdict covers this source and heard delivery. `--media` re-decodes and
remeasures; `--rebuild` reconstructs the delivery and compares its digest. A
failure leaves any binding pending. Reviewers still interpret terms, listen and
check platform permission themselves.
