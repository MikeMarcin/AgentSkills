# Offline intake, external state and handoff

## Standalone HTML and offline import

- `html --state DIR --output FILE` creates a self-contained `file:` page
  (refuses to overwrite an existing file). It caches partial progress in
  browser localStorage when available and always offers copy/download of
  partial JSON. Browser storage is only a convenience, never durable intake.
- Exports bind `state` and `definition` and carry human responses only (agent
  observations are displayed but cannot be forged through import; regenerate
  the HTML after new agent observations). Never put secrets in exports.
- `import --state DIR --file FILE` (`-` reads stdin) validates and applies the
  submitted partial set atomically in step order. Repeating identical answers
  is idempotent; conflicting answers refuse (preserve existing results and
  regenerate HTML).
- **Paused sessions**: `import` refuses a paused state — run `resume --state DIR`
  before `import --state DIR --file FILE` so an offline export cannot silently
  clear another driver's pause.

## External runtime state (personal workflows)

Supply `--state RUNTIME/wizard/SESSION --source-root SOURCE` on every command,
including `resume` and `import`. `--state` must resolve outside all worktrees
and Git metadata of `SOURCE` (linked state paths refuse). Wizard executes no
source commands; the agent runs authorized checks in `SOURCE` and records
`observation` steps.

## Live host and attended-review handoff

- Live `serve` binds `127.0.0.1` on an OS-chosen port with a capability URL
  (keep it private) and saves each answer to `state.json` before confirming.
  Closing the browser tab does not stop the host; `stop` authenticates via the
  recorded capability.
- To hand off from `attended-review`, put
  `{"state": "/abs/path/to/state", "instructions": "..."}` (plus optional live
  `url`) in the candidate's `wizard` field. This is a driver handoff, not a
  package dependency: a paused or completed wizard never releases attended
  protection or implies a human verdict.
