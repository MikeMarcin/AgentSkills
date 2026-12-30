# Hosted review

Use hosted review when an enrolled project stores review material and collects
decisions on its hub. Designated reviewers can hand back a shared review
without waiting for the owner (the poller accepts owner-only v1, delegated v2
and multi-author v3 snapshots). The work machine can disconnect after
publication.

## Configure a checkout

Resolve `REVIEW` to `python3 /path/to/attended_review.py --repo-root
/path/to/checkout` (keep consistent `--state` and `--registry` on every call).
Routing comes from the selected checkout, not the skill link.

Place `<checkout>/.mask/skill-config/attended-review/project.json` to opt new
sessions into hosted mode (or `"mode": "legacy"` explicitly; absent defaults
to legacy):

```json
{
  "schema": "attended-review.project.v1",
  "mode": "hosted",
  "hosted": {
    "origin": "https://producer.example.ts.net",
    "project": "design",
    "owner": "owner@example.invalid"
  }
}
```

`hosted.installation` is optional in the file (omit when operators differ, or
keep internal origins/identities local and Git-excluded). The profile must be
valid UTF-8 JSON with unique keys, ≤64 KiB, regular file within the checkout,
and **no credential or unknown fields** (rejected without echoing values). Run
`REVIEW project-config` before first publication to verify the resolved path,
mode and normalized route without touching state or credentials.

## Prepare and publish

```text
REVIEW project-config
REVIEW init --manifest /path/to/manifest.json
REVIEW prepare --candidate caption --candidate layout
REVIEW hosted-publish --installation workbench --title "Release review" \
  --candidate caption --candidate layout
```

`init --hosted` or `init --legacy` overrides the checkout file on a new
session; existing sessions retain their initial mode even if the file changes.
Omit `--installation` if supplied by the profile; to override or publish
without a profile, pass `--origin`, `--project`, `--installation` and `--owner`
together.

Verify the intended route before setting `ATTENDED_REVIEW_HOSTED_TOKEN`
(`publish` and `handback` scope for the installation/project; owner must own
the project). Producer verifies TLS for the saved origin and refuses redirects.

Repeat `--candidate` in review order (each must be prepared, protected and
unanswered). Keep sensitive data out of all shared text and assets.
- **Included text**: title, criteria, options, legacy `content`, v3 `why`,
  `document`, `note` and audio instructions (≤8,000 chars combined per item;
  `/word`-style path tokens after whitespace/quotes are rejected by
  `PRIVATE_TEXT`).
- **Omitted on publish**: local paths, launch/prepare commands, v3 `steps`
  (text and values), `not_in_round`, `waivers`, `setup.note`, existing
  decisions/feedback and credentials.
- **`--include-media` limits**: up to 8 assets per item, ≤8 MiB per asset;
  only 8-bit static PNG (≤4096×4096, ≤16 MiB decoded, **no `tEXt`/`iTXt`/`zTXt`
  metadata chunks**, no JPEG/WebP/SVG — note `examples/cue_audition.py` SVG
  waveforms require PNG conversion or legacy mode) and PCM WAV (1–2 ch,
  8–96 kHz, 8/16/24/32-bit).
- **Picture comparisons** (`compare`) travel with `--include-media` and count
  within the 8 assets. 4K captures exceed the decoded limit, so crop them. The
  helper first asks the hub whether it can show comparisons. If not, it refuses
  and saves nothing, so update the hub and publish again.
- **`--include-links` limits**: up to 8 HTTPS links per item with no
  credentials, queries or fragments.

`hosted-publish` saves the exact manifest and media locally before sending.
After interruption, re-run `REVIEW hosted-publish` with no selection or route
flags (a different package needs a new state directory). Share the collaboration
origin, project and returned review ID.

## Receive Hand Back

After the reviewer chooses **Freeze and hand back**, run `REVIEW hosted-poll`
from the **original checkout and original session directory** (copies in
another directory cannot receive or ACK; restoring a backup requires the same
directory). `waiting` means no queued delivery yet; a valid delivery records
decisions + Hand Back marker, writes `session.json` before ACKing and returns
`delivered`.

Retry `hosted-poll` after interruption — it recovers archive creation or ACK
without duplicating decisions or Hand Back markers (and repairs hub ACK state
after a hub backup restore). Reconcile via `status --after SEQUENCE`.

## Recovery edge cases

- **Hub reports "Needs attention"**: inspect the original session; re-prepare
  any candidate that lost protection against the same fingerprint. If a
  restored DB lacks the local delivery receipt while the hub still queues
  delivery, matching `session.json` is kept and conflicting `session.json` must
  be moved aside before retrying. Changed material needs a new hosted session.
- **Legacy DB without directory binding or lost receipt after hub ACK**:
  preserve DB and archive; ask the enrolled owner to export the frozen result
  for manual reconciliation or start a new hosted session (releasing any
  conflicting exclusive resources from the original checkout via
  `resume-development --candidate ID`).
