# Repository retention

In this mode a collaborator with a fresh clone and no library mount can fetch
an adopted recording, verify it and reproduce the approved delivery. The
adopted original and any distinct heard delivery are committed as Git LFS
objects with a per-cue receipt. Previews, rejected candidates and unqualified
bytes stay in operator scratch. For `pcm16-v1` and `layers-v1` edit/mix specs,
see [render recipes](recipes.md).

## Layout under the media root (default `audio`)

| Path | Contents |
|---|---|
| `sources/<source-sha256>.<ext>` | Unmodified bytes of one adopted original, content-addressed. |
| `renders/<delivery-sha256>.wav` | Exact heard delivery when a distinct PCM render was made (identity edits point to the source). |
| `rights/<note>.md` | Sanitized rights note (may cover several items if it names pack edition, audience and use). |
| `records/<cue>-v<N>.json` | Receipt (`v1` for a cue's first receipt; increment `N` on replacement). |

Reuse existing objects by digest. Before adding a new original format, add a
path-specific LFS rule and verify with
`git check-attr filter diff merge text -- <path>`. Never rename a container to
pass a format check. Copy only the exact source and distinct approved render,
recheck digest and byte count, and stage media, receipt and rights note
together by exact path (commit/push need separate authorization).

## Receipt

Use observed values; keep the receipt in scratch while any grant or verdict is
pending:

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
    "measurement": "<complete measure output>"
  },
  "delivery": "<same shape for the heard delivery>",
  "recipe": {"kind": "identity"},
  "rights": {
    "raw_repo": "allowed",
    "platform_host": "allowed",
    "note": "<media root>/rights/<note>.md",
    "note_sha256": "<sha256 of committed note>"
  },
  "approval": {
    "verdict": "approved",
    "source_sha256": "<frozen original>",
    "heard_sha256": "<exact delivery heard>",
    "review_ref": "<nonpersonal review decision and date>"
  }
}
```

- **`platform`** is required: `"roblox"` (requires `platform_host: "allowed"`
  and [Roblox import profile](roblox.md)) or `null` (neither applies).
- **Identity recipe**: `delivery` equals the whole `source` object.
- **`layers-v1` receipt**: replaces `source` with `sources` (1–16 entries
  sorted by unique `sha256`, each carrying nonempty `provider`, `item` and
  `revision`, every source used by at least one layer and every layer naming a
  listed source), replaces `approval.source_sha256` with sorted
  `source_sha256s`, requires a distinct `delivery` render, and covers all
  sources (including team-owned synthesized stems) under `rights`.

## Fresh-checkout verification

From a clean checkout at the target commit with Git LFS and no library mount or
shared author LFS cache:

```sh
git lfs pull --include="<media root>/sources/*,<media root>/renders/*" --exclude=""
python3 <skill>/scripts/audio_selection.py verify <media root>/records/<cue>-v1.json \
  --repo . --ref HEAD --media-root <media root> --media --rebuild
```

`verify` checks receipt and LFS pointer blobs at the named commit, materialized
sizes/digests, rights grants/note digest, verdict coverage and delivery
platform profile. `--media` re-decodes and remeasures; `--rebuild` reconstructs
the delivery and compares its digest. Any failure keeps binding pending; human
reviewers still verify terms, listening and platform permission.
