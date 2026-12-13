# Session contract, versions 1, 2 and 3

## External runtime state

For personal workflows, pass `--repo-root SOURCE --state RUNTIME/attended-review` on every command. The explicit state directory must be outside the source checkout; symlink resolution applies before this check. Session reuse refuses a different source checkout. Candidate path protection and preparation command working directories remain anchored to SOURCE. Use the same external `--registry` across cooperating drivers.


All commands print JSON. Errors print JSON to stderr and return 1. Supply `--repo-root ABSOLUTE_CHECKOUT` before the subcommand. Drivers for the same resolved checkout share its `.mask/attended-review/` runtime directory. Separate Git worktrees resolve to distinct roots. The tool does not infer roots from installed skill links.

## Session routing

Before initializing a new session, `project-config` shows the default mode and
hosted producer route read under the selected checkout, without opening session
state. `init --hosted` and `init --legacy` override that default for a new
session. Existing sessions keep the mode selected at first initialization.
See [Hosted review](hosted-review.md) for the checked profile format,
first-publication routing and saved binding.

## Formats and compatible resume

Version-1 manifests and decision imports keep their established meaning, including
legacy `media` audio. Explicit audio questions require manifest version 2. The page
exports version-2 intake so older importers reject it instead of dropping feedback.
Reading a version-1 session does not change its bytes, fingerprints or verdicts.
An extension mutation upgrades state to `schema_version: 2`, identifies
`runtime_format: "attended-review.state.v2"` and `minimum_helper_version: 2`.
Resume that state with this version-2-compatible helper, using the same source,
state and registry paths; keep the upgrade with the session when transferring it.
An old helper is not a compatible downgrade. Future unsupported state versions refuse.

Manifest version 3 adds [named question parts and kinds](#question-format-manifest-version-3).
Initializing one upgrades state to `schema_version: 3`
(`attended-review.state.v3`, `minimum_helper_version: 3`): an older helper would
publish a build question without its launch check. Decision intake stays version 2.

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
      "content": "Open the prepared build. Compare the default and narrow layouts.",
      "paths": ["app/ui/**", "fixtures/layout"],
      "resources": ["install:desktop-preview"],
      "prepare": {
        "speed": "quick",
        "argv": ["python", "scripts/prepare_preview.py"],
        "timeout_seconds": 300
      }
    }
  ]
}
```

Required: nonempty `id`, `title`, `revision`, and a nonempty string array `criteria`. Optional `content` is plain text, never evaluated Markdown or HTML. `paths` and `resources` default to empty arrays. `paths` are checkout-relative paths or glob patterns. Use forward slashes consistently in supplied paths. A directory path also protects its descendants. Glob matching uses Python `fnmatch` semantics: `*` can span separators, so choose narrow patterns. Protection is a coordination contract: agents query conflicts before mutations and judge which changes matter; it is not a filesystem watcher or mandatory rehash of the entire repository.

`resources` names shared devices, mutable installations, fixtures or other resources. Use stable canonical names (for example the resolved absolute installation path prefixed by `install:`), consistently across all drivers/checkouts on the machine. Different aliases for the same device cannot be detected automatically. Claims are exclusive by default, including different candidates within the same session. Preparing a command never shares another candidate's claim because it may mutate the resource.

An optional `resource_versions` map can share a **static** resource with the same explicit immutable version across candidates/checkouts:

```json
{"resources":["install:desktop-preview"],"resource_versions":{"install:desktop-preview":"build-abc123"}}
```

Both the existing and joining candidates must have no `prepare` command to share a claim. A preparation command owns an exclusive claim even if it declares the same resource version. The driver must truthfully identify the installed build and ensure it remains stable. Resources without matching versions conflict. Registrations are machine-local, at `~/.mask/attended-review-resources/`; all processes coordinating a resource must use that same directory. For fixtures or a configured shared location use `--registry PATH` or `ATTENDED_REVIEW_REGISTRY`. Remote device/farm ownership requires the repository's existing station adapter; this local registry does not coordinate disconnected machines.

`prepare` is optional. Without it, `prepare` makes already assembled static review material ready, except a version-3 build question, which waits for a launch check. With it, `argv` is a nonempty string array executed directly in the checkout without a shell; `speed` is `quick` (default) or `slow`; `timeout_seconds` defaults to 300, at most 86400. Only explicit CLI preparation executes commands; HTTP never does. Review these arguments as code and prefer existing repository tools. Logs remain in the session directory. Failed/conflicting preparations remain waiting with a concise reason while other candidates proceed. Preparation exit 0 records only that objective result. Use an adapter's readiness check or driver `ready --evidence` when a successful installer alone is insufficient.

Optional presentation:

- `options`: nonempty array of unique strings for a coupled selection group. The human selects one or more together; that group is one bounded decision. An independent acceptance should be a separate candidate.
- `launch`: `{label, command}`, and `copy`: labelled values the candidate asks to be pasted elsewhere. Both are shown for copying and never executed; both bind the candidate's fingerprint.
- `media`: array of `{kind: "image"|"audio"|"video", url: "data:image/png;base64,...", label: "..."}`. Inline data URLs make the offline file self-contained; keep evidence reasonably sized. For live applications the driver launches/captures directly instead of embedding a giant recording.
- `wizard`: textual `state`, `instructions` and optionally `url` for the standalone wizard companion. The driver prepares/opens its manual steps, observes its durable progress, then resumes review. This is a handoff, not a Python import dependency or automatic approval from wizard completion.
- `metadata`: descriptive information ignored for candidate identity and control flow.

`init --manifest FILE` adds/updates only listed candidates, preserving others and existing decisions. A SHA-256 fingerprint binds ID, revision, title, criteria, presentation and declared immutable resource versions; wizard host URLs, preparation metadata and unrelated repository HEAD do not invalidate it. Updating protected candidate material or protection definitions refuses until explicitly released. After release, changed material creates a new pending candidate and retains the old version/verdict in local history. Reusing unchanged material retains the decision; choose a new meaningful revision for an intentional new review. Unknown top-level candidate fields refuse rather than overwriting runtime state.

### Audio questions (manifest version 2)

Use the same candidate model and queue, with `question_type: "audio"` and an
`audio` object. Required text fields are `url` (inline `data:audio/...`), `purpose`
and `scope`; optional text fields are `variant`, `context`, `listen_for` and
`reject_if`. Existing `title`, `criteria` and `content` carry the question and
listening criteria.

Include a waveform preview for every audio clip by default; the user need not ask.
Reuse a trustworthy preview of the exact supplied clip, or prepare one with existing
available tools before `init`/`prepare`. Add a spectrogram when it helps judge
frequency content, noise, pitch or timbre. Choose readable time and
amplitude/frequency scales and label any excerpt so its relation to the clip is
clear. Preserve the reviewed audio bytes; preview preparation grants no authority
to normalize, trim or otherwise transform the clip, or to install dependencies.

Embed these producer-prepared images in `media` as self-contained inline data URLs.
They participate in candidate identity alongside the other judgment material;
descriptive provenance belongs in `metadata`. Check that each image represents its
exact clip and renders before publishing the candidate. If a trustworthy preview
or suitable tooling is unavailable, state the missing preview and reason concisely
in visible `content`, then continue with the playable review material. A missing
preview alone does not block review. Diagnostic images supplement listening and
establish no human verdict. The helper displays supplied images; its runtime
remains standard-library-only and generates no diagnostics.

Each audio question accepts or rejects one exact clip for that purpose. It cannot
have selection `options`. Optional `comparison_group` text links alternatives in
sequential navigation; it has no answer or protection semantics and does not bind
identity. Several clips may be accepted, or none; unanswered siblings stay pending.
The type, clip bytes and every supplied `audio` field bind the fingerprint, alongside
existing review material. Adding no new fields leaves legacy fingerprints unchanged.
Clip or purpose changes require explicit release, a meaningful new revision and
re-preparation. Previous feedback/verdicts remain in candidate history.

The player offers play/pause, native seek, replay from the beginning and an explicit
loop toggle. Playback requires reviewer action. Switching questions starts the next
clip at zero and pauses the previous one; pause and handback stop playback. Status
refresh and feedback saves preserve the active media element, position, playback,
text edits and focus. Playback/decode errors appear beside the player and as durable
`playback-error` events (offline diagnostics travel with the export). They establish
no answer or evidence that the reviewer listened. Timestamp insertion adds ordinary
text to feedback; it does not transform audio or create a second feedback system.

See [the portable example](../examples/README.md) for a mixed session.

## Question format (manifest version 3)

Version 3 gives each question named parts and a kind, and checks them. The
[authoring reference](question-authoring.md) explains how to write them, with a
template per kind and a before-and-after example. This section is the helper's
contract; both name the same parts, kinds, limits and rule IDs.

A candidate keeps `id`, `revision`, `title`, `criteria` (What to check), `options`,
`media`, `audio`, `comparison_group`, `paths`, `resources`, `resource_versions`,
`prepare`, `wizard` and `metadata`. `content`, `copy` and `question_type` are
refused; version 3 uses these instead:

- `kind`: `build`, `design`, `decision` or `audio` (`audio` implies the
  [audio question](#audio-questions-manifest-version-2) fields).
- `why`: one sentence. `note`: free text for what fits nowhere else.
- `reference`: labelled images of what was approved, or the string `"none"` when
  no earlier design exists. `now`: labelled images of what the reviewer should
  see. Each image is `{url: "data:image/...", label, option?}`; `option` names the
  option a design image shows.
- `steps`: `[{text, value?}]`, numbered; `value` is offered for copying.
- `links`: `[{label, url}]`, `http` or `https` only, opened in a new tab. A local
  file is opened by `launch`, never linked.
- `not_in_round`: known gaps the reviewer should not judge.
- `document`: text the reviewer is asked to read. It is material: not budgeted or
  scanned.
- `waivers`: `{RULE_ID: reason}`; the page shows each reason on that question.
- `setup`: the ID of a top-level `setups` entry, `{launch?, note?}`. The helper
  copies the setup's `launch` into each question without its own, and stores
  `setup` as `{id, note}`. The page shows the note once on entering the group.

Every part binds the candidate fingerprint, including waivers and the resolved
setup. The page renders the parts in this order on the live and offline pages:
setup note (on entering its group), title, Why, What to check, waiver reasons,
Reference beside Now, other material (document, audio, media), Open it (`launch`),
Try, Links, Not in this round, Note, then the decision and collapsed provenance.
Provenance lists the candidate ID, kind, revision, fingerprint, metadata, paths and
resources; no version shows the revision above the title.

Required parts by kind, with their rule IDs: build needs `launch` (`build-launch`),
a Now image (`build-now-image`) and a stated reference (`build-reference`); design
needs an image (`design-image`) and an image for each option
(`design-option-image`); decision needs two or more options or a document
(`decision-material`). A question without a kind breaks `kind-required`.

Limits on driver-written text, by rule ID: `title-words` 12; `why-words` 25;
`check-count` 3 and `check-words` 20; `step-count` 5 and `step-words` 20;
`not-in-round-count` 3 and `not-in-round-words` 15; `note-words` 60;
`option-count` 6 and `option-words` 15; `image-label-words` 12;
`waiver-reason-words` 25; `setup-note-words` 40. Words are whitespace-separated.
`no-path-or-url` refuses an absolute path or URL in any of that text;
`no-long-hex` a hex string of 12 or more characters in the title, Why, What to
check, steps or options; `no-tracker-id` an ID such as `ABC-123` in the title, Why
or What to check, except standards such as SHA-256, ISO-8601 and UTF-8. Launch
commands, step values, link URLs, metadata, `document` and audio fields are not
checked.

A build question becomes ready only after a launch check: a `prepare` command that
exits 0, or the driver's `ready ID --evidence TEXT`. Without a command, `prepare`
leaves it waiting with a `preparation-stopped` reason naming the missing check;
static publication does not make it ready. The helper never runs a launch command.

`init` refuses a version-3 manifest that breaks any unwaived rule and saves
nothing. Its error JSON keeps `error` and adds the report: `format: "checked"`,
`refused`, every `violations` entry as `{candidate, rule, part, message, fix}`,
`waived`, `waivers` and per-question driver-written `words`. A successful `init`
returns that report as `checks`. `check --manifest FILE` prints the same report
without reading or writing a session and exits 1 when `init` would refuse.
Versions 1 and 2 are admitted unchanged; their report has `format: "unchecked legacy
format"`, never refuses, and maps `content` to Note and a launch with no image to
`build-now-image`. Waivers apply to every rule except `kind-required`,
`setup-note-words` and `waiver-reason-words`; an empty reason or unknown rule is a
format error.

## Commands and driver contract

| Command | Behavior |
|---|---|
| `init --manifest FILE` | Merge selected candidate definitions into the checkout's one session. Version 3 refuses rule violations; every version reports `checks`. |
| `check --manifest FILE` | Report question-rule violations without a session; exit 1 when `init` would refuse. |
| `prepare [--candidate ID] [--max-items N] [--include-slow]` | Publish static candidates first, then quick preparation, optionally slow. Each result is immediately durable. |
| `ready ID --evidence TEXT` | Driver records relevant preparation evidence and protects a candidate after its own adapter work. |
| `observe ID --evidence TEXT` | Append an objective observation; never a human decision. |
| `status [--after SEQUENCE] [--full]` | Compact candidate summaries include saved feedback, verdicts and playback errors; optional new events and full presentation/observations are available. Save the returned sequence as the driver cursor. |
| `start [--keep-preparing]` | Resume review and request cancellation of active prep by default. The current invocation stops, including its remaining queued preparation commands. Previously ready items remain available. |
| `pause` | Record a pause; preserve candidate protection and partial verdicts. |
| `hand-back` | The reviewer has finished. Records nothing; marks the session handed back and reports what was decided and what was left, including `feedback_pending` IDs for unanswered questions with saved feedback. `handed_back` clears again when a candidate is added or re-prepared, review starts, or resume-development releases candidates, so it describes only the current queue. |
| `wait [--after SEQUENCE] [--kind KIND ...] [--timeout SECONDS]` | Block until an event newer than the cursor of a requested kind exists (default `handed-back` and `decision`), print those events on one line and exit 0. A timeout exits 1 with the current sequence. Use `--kind handed-back` for the normal review boundary. Host orchestration follows [Driver waiting](driver-wait.md); process exit alone does not guarantee a model wake. It inspects the active event cursor. Legacy sessions wait on the JSON file's modification time. |
| `conflicts --paths PATH ... --resources KEY ...` | Return overlapping local path/shared resource protections before modifying them. |
| `resume-development --paths PATH ... --resources KEY ... [--candidate ID]` | Release only selected affected candidates; unanswered ones become waiting. `--all` explicitly releases the whole checkout session. |
| `serve [--tailscale] [--tailscale-port PORT] [--tailscale-bin FILE] [--hub ORIGIN \| --no-hub]` | Start a foreground host or attach to this checkout's host. `--hub`/`--no-hub` configure optional [hub publication](#optional-hub-publication). Agents choose `serve --tailscale` by default for every session under the [Tailscale contract](tailscale-serve.md); bare `serve` retains loopback for explicit local choice or deliberate fallback. |
| `stop` | Authenticate to and stop only the recorded host. Prepared candidates remain protected. |
| `hub-config set ORIGIN \| show \| clear` | Manage this user's [machine default hub](#machine-default); no session is needed. |
| `html --output FILE` | Create standalone self-contained HTML after preparation. |
| `import --file FILE` | Validate and atomically intake partial answer/feedback JSON; `-` reads stdin. |

Prepare runs outside state locks, so other drivers and the UI can use already ready work immediately. Start/interruption cancels the current preparation invocation and its remaining queue, including interruption between commands. It cancels the current command tree (native Windows `taskkill`, POSIX process group). The cancelling item remains protected until the process exits and cleanup releases it. A command intentionally launching a detached/background installation must supply its own bounded adapter and cleanup; do not use such commands as generic prepare steps. Independent completed candidates remain ready. Ctrl-C retains prior progress.

`status` reports `waiting`, `preparing`, `cancelling` or `ready`, plus explicit decision/protection state. Preparation failures are waiting, not human rejection. New events are `candidate`, `preparing`, `ready`, `preparation-stopped`, `observation`, `decision`, `feedback`, `playback-error`, `handed-back`, `paused`, `review-start` and `resume-development`. Only `decision` is a user verdict; `handed-back` says the reviewer stopped, not that anything was approved. Complete acceptance in the authoritative board via the driver; never infer it from phase, pause or observation. If a host dies, decisions remain in active state and `serve` replaces the stale host entry. Session hosts do not own protection lifetimes.

## Decision intake and offline fallback

Server UI POSTs each user decision immediately, even while no driver is running. Offline HTML retains local browser progress when storage is available and exports any partial set. Both feed this exact format:

```json
{
  "schema_version": 1,
  "session": "SESSION_ID_FROM_STATUS",
  "decisions": [
    {
      "candidate": "APP-0042-layout",
      "fingerprint": "FINGERPRINT_FROM_STATUS",
      "decision_id": "unique-id-for-this-verdict",
      "outcome": "accept",
      "note": "Optional human explanation"
    }
  ]
}
```

Outcome is `accept`, `reject` or `select`. `select` additionally requires a nonempty unique `selected` list from the candidate's options. Groups accept `select` or `reject`. Skip/pause produce no verdict. The user can review one candidate and leave all others pending. Repeating the same operation ID and content is idempotent, even after later edits. Reusing an ID with different content refuses. A new `decision_id` revises an answer and retains the previous submitted content in `superseded`/`decision_history`; `outcome: "withdrawn"` clears only the answer and retains feedback. A changed clip or judgment material uses a new candidate revision and preparation instead.

Intake validates session, candidate fingerprint and prepared/protected state, then atomically saves the supplied partial set. A malformed/stale set saves none of that set. It never requires all candidates to be decided. Offline exports include already completed decisions safely; a stopped or changed preparation may cause an old offline export to refuse, which requires checking what was actually reviewed rather than claiming new acceptance.

### Shared feedback and version-2 intake

All question types share feedback. Version 2 keeps the same `session` and
`decisions` array (which may be empty), plus optional `feedback` and `diagnostics`
arrays. An unanswered comment is a feedback entry, never a synthetic verdict:

```json
{
  "schema_version": 2,
  "session": "SESSION_ID_FROM_STATUS",
  "decisions": [],
  "feedback": [{
    "candidate": "death-C",
    "fingerprint": "FINGERPRINT_FROM_STATUS",
    "feedback_id": "unique-id-for-this-edit",
    "note": "Reject for death; consider for pain",
    "attachments": [],
    "expected_feedback_id": null
  }]
}
```

Feedback saves before an answer, across navigation, pause, page reload and host
restart. It does not increase the answered count. Submitting an answer includes the
current feedback, and the host files the answer's note as the current feedback
(`answer:` plus its `decision_id`). The page bases the next edit on that entry, so
a note typed after Accept or Reject, or before changing one to the other, is
saved with the answer rather than refused as a change made elsewhere. Editing
feedback on an answered question preserves its outcome, retaining prior feedback
and submitted answer content in history. Clearing feedback is an explicit empty
note/attachment save: the reviewer empties the note and removes each attachment, and
that edit saves like any other. Clearing an answer preserves feedback.
Reuse suggestions do not approve another use, create tasks or authorize integration.

Each feedback entry needs `feedback_id`, candidate and fingerprint; `note` defaults
to empty, `attachments` to empty. Answers/feedback accept up to four attachments in total, each
with a nonempty `name` and inline `data` (image or sound example). The per-image
bound is 4 MiB of data-URL text. The UI accepts source files up to 3 MiB so encoding
fits that bound. The whole CLI/HTTP intake is at most 20 MiB; use bounded partial
exports if needed. Limits are unchanged. Both arrays validate as one atomic set
against the session and prepared/protected fingerprint. A stale member saves none.
Optional `expected_feedback_id` on feedback or answers refuses an overwrite if the
current feedback ID differs (`null` means none); matching retries remain no-ops.
Exports omit this concurrency precondition so an offline set can be deliberately
reconciled by its driver after checking the candidate.

Live text edits debounce into session saves; navigation and handback flush edits.
The page has no separate save button: the note's status reads saving, saved or
not saved. A failed save retains the local draft, reports failure and offers
retry/export;
handback waits for a successful flush. A status refresh never replaces a dirty
editor. Browser storage failures warn that export is required. Offline storage is
only a convenience until the driver imports the partial version-2 export; offline
answer withdrawal is exported explicitly even for an answer embedded in the page.

For SQLite sessions, the live page opens a compact queue from `/api/status`.
It fetches only the selected card's presentation from `/api/card-material`
using the candidate ID and fingerprint. After a save or poll, `/api/changes`
returns the changed cards and current review markers in pages of committed
revisions. An unchanged cursor has an empty delta. The browser retains material
for a fingerprint it already loaded and leaves dirty drafts in place. Use
`/api/status?material=include` for an explicit full snapshot.

An existing JSON session still serves its initial full snapshot and uses
`/api/status?material=omit` for refreshes. Omitted presentation fields are listed
in `material_omitted`, and older decision and feedback histories are left out.
Both runtimes run one poll at a time and ignore stale replies.

Optional `diagnostics` entries hold candidate, fingerprint, `diagnostic_id` and a
nonempty `message` of at most 2000 characters. They record playback errors only,
with the same identity/prepared-state validation and idempotent operation rules.
They carry no verdict. Normal `wait --kind handed-back` ignores feedback and
playback activity; no driver/model loop is added.

The UI has direct Accept/Reject controls (Choose selected/Reject all for
options); the pressed control is the recorded answer, and pressing it again
records nothing new. A System/Light/Dark theme control is a browser preference
kept only in local storage; it is never session state, exported or logged. It has one-click partial export/copy/download and no large Markdown packet. Live API errors never display a false saved confirmation. Offline storage failures explicitly prompt export before closing. Active session state is the durable record; browser localStorage is only a convenience cache until import.

## Optional hub publication

This section covers pass-through summaries. For reviews conducted on the hub's
collaboration page, see [Hosted review](hosted-review.md).

A session can publish a private summary to a review hub: one always-on page that
lists active reviews across checkouts, harnesses and machines. Publication is opt-in,
per session or once per machine, best effort, and changes nothing about review,
intake or protection.
The hub is read-only for reviews; decisions stay on this session's page or `import`.

### Configuration

`serve --hub ORIGIN` selects a destination; otherwise a nonempty
`ATTENDED_REVIEW_HUB`, then the session's saved choice (a destination or an explicit
disable), then the [machine default](#machine-default) applies. `serve --no-hub`
overrides all of them, clears the saved destination and cancels pending delivery; it
cannot retract a record already sent, so that hub entry becomes stale. The flags are
mutually exclusive and also apply when attaching to a running host, which then
publishes to the new choice. Only `serve` reads the flags, environment and machine
file; the running host and later mutating commands reuse the saved setting from any
shell.

`ORIGIN` is a Tailscale Serve HTTPS origin: `https://NAME.ts.net` with an optional
port, and no userinfo, path other than `/`, query or fragment. An invalid flag or
environment value is a configuration error (exit 1) before anything changes.
Delivery verifies the certificate for that name, refuses redirects and sends no
credential; tailnet access rules are the hub's only access boundary.

The setting, the publication revision and the current diagnostic live in
`hub.json` (and a transient `.hub-lock`) in the runtime directory, outside the event
stream. A session that never enabled publication, on a machine without a machine
default, gains no files, fields, output or network activity.

### Machine default

Once the owner configures a machine default, every session served through Tailscale
on that machine publishes there with no per-session flag, whichever harness or shell
runs it. Agents need not pass `--hub`; they still present the session URL as usual.

```sh
python3 scripts/attended_review.py hub-config set https://HUB.ts.net
python3 scripts/attended_review.py hub-config show
python3 scripts/attended_review.py hub-config clear
```

The file is `$XDG_CONFIG_HOME/attended-review/hub.json` when `XDG_CONFIG_HOME` is an
absolute path, otherwise `~/.config/attended-review/hub.json`; on Windows it is
`%APPDATA%\attended-review\hub.json`. A nonempty `ATTENDED_REVIEW_HUB_CONFIG` names
another path (tests use disposable ones). Its whole content is:

```json
{"schema": "attended-review.hub-config.v1", "hub": "https://HUB.ts.net"}
```

`set` validates `ORIGIN` by the rules above (exit 1 before writing), creates the
directory owner-only and replaces the file atomically with mode 0600. `show` reports
`path`, the validated `hub` (or `null`) and `configured`, plus a `warning` when the
file is unusable. `clear` removes the file and reports whether one existed. A host
already running picks up a change the next time `serve` runs or attaches.

At `serve`, a session with no saved choice adopts the machine origin, marked in its
`hub.json` as following the machine default; such a session follows later changes to
the file at each `serve`, while an explicit `--hub`, environment or `--no-hub` choice
stops following it. A saved explicit disable keeps winning over the file. `--no-hub`
on a session with no saved metadata records that disable only when a machine file
exists; with no file there is nothing to outrank and nothing is written.

A missing file changes nothing. An unreadable or invalid file (wrong keys or schema,
not JSON, larger than 64 KiB or an invalid origin) publishes nothing and never fails
a command; `status` of a session that would follow it reports
`"hub": {"warning": {"time": ..., "message": "machine hub config: ..."}}`. Messages
name only the problem, never the file's content.

### Record (wire contract version 1)

Each publication is `PUT ORIGIN/api/sessions/SESSION_ID` with
`Content-Type: application/json`, no `Origin` or `Authorization` header, and exactly
these fields:

```json
{
  "schema": "attended-review.hub-record.v1",
  "session_id": "3f0c...",
  "repo": "checkout (AgentSkills)",
  "machine": "studio-mac",
  "harness": "claude",
  "url": "https://studio-mac.example.ts.net:8443/#token=...",
  "state": "ready",
  "counts": {"waiting": 1, "ready": 2, "answered": 1, "total": 4},
  "sequence": 42,
  "publication_revision": 7,
  "updated_at": "2026-10-30T18:04:11.512345+00:00"
}
```

- `session_id` is the session `id`, also in the path. `repo` is the checkout
  directory name, plus ` (NAME)` when the `origin` remote's basename differs; the
  remote string itself is never sent. `machine` is the host name. Labels are at most
  200 characters.
- `harness` is `claude`, `codex` or `unknown`, detected from the environment of the
  host that served through Tailscale (`CLAUDECODE=1`; `CODEX_THREAD_ID` or
  `CODEX_SANDBOX`). Later CLI callers do not relabel it.
- `url` is the complete Tailscale capability URL, or `null` when no published
  transport is live. It is never `local_url`, a loopback/offline link or a bare origin.
- `counts` are disjoint: `answered` has a current decision; `ready` is unanswered,
  ready and protected; `waiting` is every other current candidate, including
  preparing, cancelling and failed preparation. They sum to `total`. Saved feedback
  alone is not an answer, and counts describe the queue while paused or handed back.
- `state` is the first that applies: `stopped` (`url` is null), `handed-back`,
  `paused`, `ready` (ready count positive), `preparing` (waiting count positive),
  `idle`. The existing rules for clearing handback apply.
- `sequence` is the review event sequence, for diagnostics only.
  `publication_revision` is a positive integer persisted before sending and larger
  for every changed snapshot, including URL rotation, shutdown and restart. It is
  assigned while holding the publisher lock and reading the committed session, so
  concurrent publishers never number an older snapshot higher. `updated_at` is when
  the snapshot changed, never a freshness authority.

The record excludes candidate titles, criteria, content, paths, remote URLs,
credentials, comments and verdicts. Labels and counts are private metadata; `url`
also grants review access. A heartbeat resends the identical record and revision.
Hubs compare revisions, not `sequence` or sender time, and treat any 2xx as receipt.

### Lifecycle and failure isolation

Nothing is published until the session has served through Tailscale with a
destination set. The host's single background worker then publishes after start,
attachment, every committed change it observes (CLI or browser) and every 5 minutes
as a heartbeat, coalescing to the latest snapshot. Graceful stop, handled termination
and transport failure attempt one final `stopped` record, spending at most one
deadline. A forced kill, sleep or power loss is visible only as hub staleness.
Without a running host, a mutating command (`init`, `prepare`, `ready`, `observe`,
`import`, `start`, `pause`, `hand-back`, `resume-development`) makes one bounded
attempt after committing; such records are `stopped`. A loopback-only host also
publishes only `stopped` records.

Each attempt has a 3-second total deadline and no immediate retry. Delivery runs
after local state commits, outside review and resource locks; the browser response
never waits for it. Delivery and publisher-metadata failures never roll back review
data or change a command's output or exit status. The current failure appears in
`status` as `"hub": {"warning": {"time": ..., "message": ...}}` and clears after a
delivery of the current revision succeeds. Diagnostics name the destination and
cause only, never the record or token. The hub's response is a receipt or error,
never an instruction.

Fixture-only overrides for disposable tests: `ATTENDED_REVIEW_HUB_FIXTURE_CONNECT=127.0.0.1:PORT`
routes the TCP connection to a loopback fixture while TLS still verifies the
configured name, and `ATTENDED_REVIEW_HUB_FIXTURE_HEARTBEAT=SECONDS` shortens the
heartbeat. Never set them for a real hub.

## Session storage and Hand Back

A new session uses `session.sqlite3` in the runtime directory. An existing
`session.json` without that database still uses the original runtime. This also
applies with `--state`. Use the current helper against an active SQLite session
for host control, preparation, resource leases, and driver status.

Each successful SQLite Hand Back publishes the same session schema as readable
UTF-8 `session.json` in that directory. The file contains the decisions, notes,
versions, attachments, and events through exactly that Hand Back marker. The
next Hand Back replaces it atomically. Use the active helper's `status` or
`wait` for later commits, and use the JSON archive for past review inspection,
literal text search, or an older reader. Keep older helpers read-only when
pointed at this archive.

If publication is interrupted, repeat Hand Back to recover its original marker.
Starting `serve` or `wait` also replays a pending export. The outstanding marker
becomes visible through status, wait, and hub publication after the file is
durable. Other card changes can commit during export. A SQLite backup uses
SQLite's backup API with a separate destination. Copy the JSON archive
separately if you need the already published revision.

## Local host and recovery boundaries

The printed URL carries a random token in its fragment. The page sends it as an Authorization header. The server binds `127.0.0.1` only, validates Host and browser Origin, limits intake to 20 MiB, denies arbitrary commands/files, disables remote content and framing with CSP, and never performs Git operations. Keep the URL private; do not publish host tokens. The default private HTTPS review follows the [Tailscale transport contract](tailscale-serve.md), including a separate loopback review listener and local-only controls. Separate worktrees/projects use separate session files and ephemeral ports. A second driver verifies the token before attaching to an existing host. Stopping one session cannot target another host.

SQLite sessions use rollback-journal transactions. Legacy JSON sessions use an exclusive directory lock and atomic replace. Both runtimes keep the shared resource registry under its existing directory lock. Acquisitions are persisted before session readiness, and session invalidation is persisted before resource release. A conservative union of old and new claims bridges these writes, so an interruption leaves protection instead of admitting a conflicting preparation. Commands report a busy lock rather than guessing that a concurrent writer is dead. After an abrupt process kill, verify no controller/prepare command is using the affected lock before removing only its empty `.lock` directory. To clear a conservatively retained claim, use the owning checkout's explicit `resume-development --candidate ID` after restoring access; do not delete the entire registry or force another session through it. These are crash recovery steps, not routine approval checkpoints.

If a preparation controller is abruptly killed, its command tree may outlive it. Verify and stop that specific tree using the repository/native process adapter, then use `resume-development --candidate ID --preparation-stopped` to record that recovery attestation and release the stale preparation. This flag is not a normal cancellation shortcut; a live controller normally acknowledges `start`/`resume-development` itself. It does not kill an arbitrary stale PID.

## Sound examples

For a mouth-made sound use a legacy page on localhost or private HTTPS.
Hosted collaboration lacks microphone attachments. Offline HTML also works
in browsers that permit file microphone access. Use **Record a sound**,
allow the microphone, stop within 15 seconds or let it stop, and play the
private preview. Discard or **Attach sound**. Attaching saves feedback
through normal autosave or offline export. No written note is required.
Removing a saved take clears it from current feedback. Prior saves can
remain in session history and exports.

After intake, run `sound-examples --output NEW_PRIVATE_DIRECTORY` with the
same session arguments. Listen to the returned WAV files and check candidate,
fingerprint and feedback ID before acting. Keep recordings private. They
illustrate intent and confer no approval or permission to ship the recording.
The recorder emits inline `data:audio/wav;base64,` mono PCM16 at 24 kHz.
