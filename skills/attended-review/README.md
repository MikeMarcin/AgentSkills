# Attended review

A portable Python/HTML companion for user-started human acceptance sessions. It shares one durable session across agent drivers in a checkout, supports partial decisions without a waiting driver, and retains a pure local HTML fallback. MASK installs data and links; it never starts the controller during installation.

See [SKILL.md](SKILL.md) for the agent workflow and [session contract](references/session-contract.md) for exact JSON and commands. The core runtime has no third-party dependencies, daemon, external database server, Git mutation, browser-triggered process execution, Bash or WSL requirement.

Use [Tailscale Serve](references/tailscale-serve.md) on the existing tailnet by
default for legacy sessions, including review at the source computer. Loopback and
offline are explicit choices or deliberate fallbacks after missing setup. Share
the complete private HTTPS link while useful independent work continues safely.
Read [Driver waiting](references/driver-wait.md) before sharing: when human input
is the only remaining dependency, qualified automatic wait/resume is standard.
A blocking wait parks the coordinator; inspect saved intake at natural work
boundaries instead while busy. Idle waiting needs an awake host and live tool
connection, with explicit manual resume when unavailable.

Optionally, `serve --tailscale --hub https://HUB.ts.net` also publishes a private
summary (counts, state and the capability link, never review content) to a review
hub on the tailnet. It is opt-in, best effort and never blocks review; see
[hub publication](references/hub-publication.md). To make
every session on a machine publish without flags, from Claude, Codex or any shell,
configure a [machine default](references/hub-publication.md#machine-default) once:

```sh
python3 scripts/attended_review.py hub-config set https://HUB.ts.net
```

An enrolled project can select [hosted review](references/hosted-review.md) for
new sessions in its checkout profile. The hub stores the selected review
material and accepts the owner's decisions while the work machine is offline. The native helper receives the frozen Hand Back
when the machine reconnects.

The session directory is `<checkout>/.mask/attended-review/`. Ignore that generated directory in the consumer. Treat its verdicts as local acceptance records and transfer the relevant evidence to the authoritative issue/RFC records through the driver. Do not commit live host tokens, full incidental logs or unrelated session history.

Write questions with [Writing review questions](references/question-authoring.md):
manifest version 3 gives each question a kind and named parts, and `check --manifest
FILE` reports rule violations before `init` refuses them. A question can
[compare pictures of one view](references/question-authoring.md#compare-pictures-of-one-view)
with a draggable line, a flip and a pixel difference.

Run focused public-path tests:

```sh
python -B -m unittest discover -s skills/attended-review/tests -v
```

Set `REVIEW_TEST_BROWSER` to a Chrome, Chromium or Edge executable to include the
picture comparison's browser test. `assets/compare.js` and `assets/compare.css` are
shared: AttendedReviewHub serves identical copies, so update it after changing them.

The implementation combines the existing SRV/sample_studio HTML review and grouped-choice concepts with the approved unified workflow. It is a new portable implementation, not a retained historical packet converter. Historical packet migrations belong outside this package.
