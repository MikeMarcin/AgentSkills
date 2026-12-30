# Session contract, versions 1, 2 and 3

All commands print JSON. Errors print JSON to stderr and exit 1. Pass
`--repo-root ABSOLUTE_CHECKOUT` before the subcommand. Drivers for the same
resolved checkout share `<checkout>/.mask/attended-review/`; separate Git
worktrees resolve to distinct roots. The helper never infers roots from skill
links. For personal workflows, pass `--repo-root SOURCE --state RUNTIME/attended-review`
(resolved outside `SOURCE`) and a consistent `--registry` on every command;
session reuse refuses a different source checkout.

Read specialized guides only when needed:
- [Question authoring](question-authoring.md) — v3 kinds, parts, limits, rules and waivers
- [Hosted review](hosted-review.md) — hub-stored collaboration reviews and `hosted-publish`/`hosted-poll`
- [Audio and sound examples](audio-questions.md) — v2/v3 audio clips, waveforms and microphone examples
- [Hub publication](hub-publication.md) — optional legacy pass-through hub & `hub-config`
- [Offline intake and recovery](offline-and-recovery.md) — intake JSON, offline HTML, SQLite archive and crash recovery

## Session routing and compatible resume

`project-config` reads the checkout's default mode and hosted route without
opening state. `init --hosted` and `init --legacy` override that default on a
new session; existing sessions retain their initial mode.

Version-1 manifests keep their established semantics. Reading a v1 session
never mutates its bytes, fingerprints or verdicts. Adding v2 features upgrades
state to `attended-review.state.v2` (`minimum_helper_version: 2`); initializing
a v3 manifest upgrades state to `attended-review.state.v3`
(`minimum_helper_version: 3`) because older helpers would publish a `build`
question without a launch check. A picture comparison needs
`attended-review.state.v4` (`minimum_helper_version: 4`) because older helpers
would leave its pictures out. Resume upgraded state with a matching helper
and identical source, state and registry paths. Future unsupported versions
refuse.

## Manifest

```json
{
  "schema_version": 1,
  "candidates": [
    {
      "id": "APP-0042-layout",
      "title": "Review the revised layout",
      "revision": "prepared-build-2026-09-05.2",
      "criteria": ["Labels are readable at the default window size"],
      "content": "Open the prepared build. Compare default and narrow layouts.",
      "paths": ["app/ui/**", "fixtures/layout"],
      "resources": ["install:desktop-preview"],
      "prepare": {"speed": "quick", "argv": ["python3", "scripts/prepare_preview.py"], "timeout_seconds": 300}
    }
  ]
}
```

- **Required**: nonempty `id`, `title`, `revision`, and nonempty string array
  `criteria`. Optional `content` (v1/v2 only) is plain text, never Markdown/HTML.
- **Protection**: `paths` (checkout-relative forward-slash paths or `fnmatch`
  globs; `*` can span separators, so keep patterns narrow; directories protect
  descendants) and `resources` (stable canonical machine-local names such as
  `install:<abs-path>`). Protection is a coordination contract queried via
  `conflicts`, not a filesystem watcher.
- **Shared static resources**: optional `resource_versions: {key: immutable_ver}`
  lets candidates/checkouts share a claim **only when neither has a `prepare`
  command** and versions match. Registrations live in
  `~/.mask/attended-review-resources/` (override via `--registry` or
  `ATTENDED_REVIEW_REGISTRY`). Remote device/farm claims require the project's
  station adapter.
- **Preparation (`prepare`)**: optional. Without it, `prepare` marks static
  candidates ready — **except** v3 `build` questions, which wait for a launch
  check. With it, `argv` runs directly in the checkout with no shell (`speed`:
  `quick`|`slow`, `timeout_seconds`: default 300, max 86400). Review `argv` as
  code and prefer existing repo tools. HTTP never runs commands. Failed or
  conflicting preparations stay `waiting` while other candidates proceed; exit
  0 alone is not human approval.
- **Optional presentation**: `options` (coupled selection group — independent
  choices belong in separate candidates), `launch` (`{label, command}`) &
  `copy` (v1/v2; displayed for copying, never executed, bound to fingerprint),
  `media` (`[{kind: "image"|"audio"|"video", url: "data:...", label}]`),
  `wizard` (`{state, instructions, url?}` handoff to standalone `wizard`), and
  `metadata` (descriptive, ignored for identity/control flow).
- **Merge & identity**: `init --manifest FILE` adds/updates only listed
  candidates, preserving others and verdicts. A SHA-256 fingerprint binds ID,
  revision, title, criteria, presentation, resolved setup, waivers and declared
  `resource_versions` (excluding wizard URL, prepare metadata and unrelated
  HEAD). Updating protected material/protection refuses until released via
  `resume-development`. Unknown top-level fields refuse.

## Question format (manifest version 3)

Version 3 gives each candidate a `kind` (`build`, `design`, `decision` or
`audio`) and named parts (`why`, `reference`, `now`, `steps`, `links`,
`not_in_round`, `note`, `document`, `waivers`, `setup`, `compare`), rejecting legacy `content`,
`copy` and `question_type`. See [question authoring](question-authoring.md) for
the authoritative rule table, exact word/item limits, waiver rules and shared
`setups`.

- Every v3 part (including waivers and resolved setup) binds the fingerprint.
- Render order: setup note (once per group), title, Why, What to check, waiver
  reasons, picture comparison (`compare`), Reference beside Now, other material (`document`, `audio`, `media`),
  Open it (`launch`), Try (`steps`), Links, Not in this round, Note, decision
  controls, collapsed provenance (never show revision above title).
- `compare` is two to six `{url, label, option?}` inline images of one view and one
  pixel size. See [comparing pictures](question-authoring.md#compare-pictures-of-one-view).
- A v3 `build` becomes `ready` only via a `prepare` command exiting 0 or
  `ready ID --evidence TEXT`; static `prepare` leaves it `waiting`.
- `init` refuses a v3 manifest with any unwaived violation and saves nothing;
  its error JSON (and `check --manifest FILE`, which needs no session) returns
  `{format: "checked", refused, violations: [{candidate, rule, part, message, fix}], waived, waivers, words}`.
  Versions 1–2 report `format: "unchecked legacy format"` and never refuse.

## Commands and driver contract

| Command | Behavior |
|---|---|
| `project-config` | Show resolved checkout profile path, default mode and normalized hosted route without touching state. |
| `init --manifest FILE [--hosted \| --legacy]` | Merge candidates into the checkout's session. v3 refuses rule violations; reports `checks`. |
| `check --manifest FILE` | Validate a manifest without reading or writing a session; exit 1 if `init` would refuse. |
| `prepare [--candidate ID] [--max-items N] [--include-slow]` | Publish static items, then quick (optionally slow) prep commands outside state locks. |
| `ready ID --evidence TEXT` | Record launch-check/adapter evidence and mark a candidate `ready` and protected. |
| `observe ID --evidence TEXT` | Append an objective observation (never a human verdict). |
| `status [--after SEQUENCE] [--full]` | Return candidate summaries (verdicts, feedback summaries, playback errors) and optional events; compact mode omits inline media and attachment blobs. Save `sequence` as driver cursor. |
| `start [--keep-preparing]` | Resume review; cancels active prep command tree + remaining queue by default while preserving ready items. |
| `pause` | Record a pause; keep protection and partial verdicts intact. |
| `hand-back` | Mark current queue handed back and report decided/remaining/`feedback_pending` IDs (clears on new prep/start/release). |
| `wait [--after SEQ] [--kind KIND ...] [--timeout SEC]` | Block until a newer matching event arrives (default `handed-back`, `decision`), print JSON and exit 0 (timeout exits 1). See [driver waiting](driver-wait.md). |
| `conflicts --paths ... --resources ...` | Query overlapping local path/resource protections before mutating them. |
| `resume-development [--paths ... --resources ... --candidate ID \| --all] [--preparation-stopped]` | Release selected candidates (unanswered become `waiting`); `--preparation-stopped` attests manual cleanup after an abrupt kill. |
| `serve [--tailscale] [--tailscale-port P] [--tailscale-bin F] [--hub ORIGIN \| --no-hub]` | Start or attach to the legacy review host (`--tailscale` default; bare `serve` for loopback). |
| `stop` | Authenticate to and stop only this checkout's host; protection remains intact. |
| `hub-config set ORIGIN \| show \| clear` | Manage user-level pass-through hub default; see [hub publication](hub-publication.md). |
| `hosted-publish ...` / `hosted-poll` | Publish selected ready candidates to an enrolled hub and retrieve frozen Hand Back; see [hosted review](hosted-review.md). |
| `sound-examples --output NEW_DIR` | Export saved microphone WAV attachments with candidate/fingerprint/feedback metadata. |
| `html --output FILE` / `import --file FILE` | Generate standalone offline HTML and atomically import partial v1/v2 JSON (`-` reads stdin). |

Phases are `waiting`, `preparing`, `cancelling` or `ready`. Preparation
failures stay `waiting` (not human rejection). Events are `candidate`,
`preparing`, `ready`, `preparation-stopped`, `observation`, `decision`,
`feedback`, `playback-error`, `handed-back`, `paused`, `review-start` and
`resume-development`. Only `decision` is a human verdict; `handed-back` means
the reviewer finished their turn, never approval.
