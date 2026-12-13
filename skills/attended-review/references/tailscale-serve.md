# Private HTTPS for legacy reviews

Use this transport for **legacy** sessions, including local or remote review
from the source computer. For hub-stored sessions follow
[hosted review](hosted-review.md). An existing review request covers its
temporary private Serve session. Installation, sign-in, HTTPS permissions,
access grants and firewall changes need their own authority. Never use Funnel.

## Share a prepared session

With Tailscale online and existing HTTPS access for the reviewer, run

```sh
python3 /path/to/attended-review/scripts/attended_review.py --repo-root /path/to/consumer serve --tailscale
```

Keep the same state and registry arguments on every call. For a CLI outside
PATH add `--tailscale-bin PATH`. Use `--tailscale-port PORT` for a specific
unused, permitted HTTPS port. The default follows the OS-assigned loopback
port and can change on restart.

Give the reviewer the **complete** private `url`, including `#token=...`,
as soon as usable. `local_url` works on the source machine. Keep both out of
commits and review content. Verified route registration alone cannot establish
certificate issuance or remote reachability. Keep the machine awake and the
foreground helper running. Follow [driver waiting](driver-wait.md).

For an optional pass-through listing, check the configured machine hub,
`ATTENDED_REVIEW_HUB` or `--hub ORIGIN`. The verified hub receives the whole
capability URL. Use `--no-hub` to opt out. For setup or diagnostics consult
[hub publication](session-contract.md#optional-hub-publication).

Report missing setup precisely. If the helper returns a first-use consent URL,
give it to the user and retry only after their setup decision. Prepared work
and saved feedback survive failure. Bare `serve` uses loopback. Offer that
or offline review by choice or as an explicit fallback.

## Lifetime and isolation

Each checkout owns one foreground mapping at `/` on its own HTTPS port.
Serve proxies a separate loopback review listener without local stop or ping
controls. Keep exact Host, Origin and bearer checks. Forwarded identity
headers grant no access. Occupied ports refuse. Drivers on the same checkout
attach to its host. Save or export unsent browser drafts before changing
origins. Only change transport or port after a local stop and restart.

Run `stop` locally with the same checkout, state and registry. Wait for the
foreground helper to exit. Shutdown acknowledgement precedes cleanup. The
helper reaps its owned foreground Serve child and closes both listeners.
For unconfirmed cleanup, forced kills or crashes, inspect
`tailscale serve status --json` against the recorded session, route and PID.
Stop only the verified owned process. Never use reset, unscoped off or
background mappings.

Private HTTPS, phone save and handback, and scoped macOS stop were observed
with Tailscale 1.102.3. Native Windows termination, sleep, app restart and
overnight waiting remain unqualified. See the [Serve CLI](https://tailscale.com/docs/reference/tailscale-cli/serve)
for foreground lifetime.
