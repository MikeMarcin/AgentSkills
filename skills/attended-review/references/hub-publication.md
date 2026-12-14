# Optional hub publication (legacy pass-through)

This reference covers optional pass-through summaries for **legacy** sessions
served over Tailscale. For hub-stored collaboration reviews, use
[hosted review](hosted-review.md).

Pass-through publication lists active legacy sessions across checkouts and
machines on one read-only Tailscale page. It is opt-in, best effort and never
changes review, intake or protection.

## Configuration and precedence

Only `serve` reads flags, environment and machine config; the running host and
later mutating commands reuse the saved choice in `hub.json` (outside the event
stream). Precedence at `serve`:
1. `serve --no-hub` — disables publication, clears any saved destination and
   cancels pending delivery (mutually exclusive with `--hub`; cannot retract an
   already-sent record, which becomes stale).
2. `serve --hub ORIGIN`
3. Nonempty `ATTENDED_REVIEW_HUB`
4. Session's saved choice (explicit origin or explicit disable)
5. Machine default (below)

`ORIGIN` must be a Tailscale Serve HTTPS origin (`https://NAME.ts.net[:PORT]`,
no userinfo, path beyond `/`, query or fragment). Invalid flags/env exit 1
before changing state. Delivery verifies TLS for that hostname, refuses
redirects and sends no credential (tailnet ACLs are the access boundary).

## Machine default

Configure once so every Tailscale-served legacy session on the machine
publishes automatically without `--hub`:

```sh
python3 scripts/attended_review.py hub-config set https://HUB.ts.net
python3 scripts/attended_review.py hub-config show
python3 scripts/attended_review.py hub-config clear
```

Config path: `$XDG_CONFIG_HOME/attended-review/hub.json` (if absolute), else
`~/.config/attended-review/hub.json` (Windows: `%APPDATA%\attended-review\hub.json`;
override with `ATTENDED_REVIEW_HUB_CONFIG`). `set` validates `ORIGIN` and writes
`{"schema": "attended-review.hub-config.v1", "hub": "..."}` atomically at mode
`0600`. A session without an explicit `--hub`/env/`--no-hub` follows changes to
this file on each `serve`. A missing file is silent; an unreadable or invalid
file (>64 KiB, bad JSON/origin) never fails commands and reports a warning under
`status.hub.warning` without echoing file contents.

## Privacy and failure isolation

- **Published**: `session_id`, checkout/repo basename (never remote URLs),
  hostname, harness (`claude`|`codex`|`unknown`), complete Tailscale capability
  `url` (or `null` when stopped/loopback-only — note `url` grants review
  access), state (`stopped`|`handed-back`|`paused`|`ready`|`preparing`|`idle`),
  disjoint `counts` (`waiting`, `ready`, `answered`, `total`), `sequence` and
  monotonic `publication_revision`.
- **Excluded**: candidate titles, criteria, content, paths, remote URLs,
  credentials, comments and verdicts.
- **Isolation**: Delivery runs asynchronously after local commit (3s deadline,
  no immediate retry, 5-minute heartbeat while serving, one `stopped` attempt
  on clean stop or offline mutation). Failures never roll back review data or
  change exit status; active failures appear in `status.hub.warning` and clear
  on the next successful delivery. Hub responses are receipts only, never
  instructions.
