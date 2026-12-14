# Driver waiting

For legacy sessions, follow the handoff steps, your host section and the
[intake and fallback rules](#intake-interruption-and-manual-resume). Hosted
sessions use [hosted-poll](hosted-review.md#receive-hand-back).

## Share now, wait when idle

Before sharing, record checkout, revision, state and registry paths, session
ID, protected candidate versions/fingerprints, consumed cursor, driver, command
and host identities privately; keep those paths identical on every call. Share
the full private link promptly.

Continue independent work within candidate protection and reconcile
`status --after CONSUMED_SEQUENCE` at work boundaries (avoid model polling
loops; a blocking outer wait parks the coordinator).

When only human input remains, use automatic waiting on a qualified host:
1. Release engineering writers, checkpoint command ownership, read `status`
   from the consumed cursor and verify session ID. Reconcile any existing
   decisions/handback immediately and persist the cursor before advancing.
2. Otherwise record waiter identity and arm
   `wait --after CHECKED_SEQUENCE --kind handed-back`. Partial decisions save
   without ending the wait; a racing handback stays observable.

## Claude Code

Arm `wait` through `Monitor` with `persistent: true` before ending the turn (a
plain background shell command's 10-minute lifetime is too short for overnight
review). Check the actual host.

## Antigravity (App and CLI)

Use manual resume until qualified. To qualify in a disposable review, test one
non-daemon background `run_command` (`IsDaemon: false`) with `--timeout 43200`,
verifying lifetime, zero idle model calls, intermediate decisions keeping it
blocked and one reactive wakeup on handback.

## Codex with code-mode tools

On a matching qualified awake runtime, hold the turn open on one pending call
(POSIX example below; native Windows needs its own qualified quoting):

```javascript
// @exec: {"yield_time_ms": 1000, "max_output_tokens": 1500}
const argv = [PYTHON, "-B", SCRIPT, "--repo-root", ROOT,
  // Include the same --state and --registry arguments when the session uses them.
  "wait", "--after", String(CHECKED_SEQUENCE), "--kind", "handed-back",
  "--timeout", "43200"];
const quote = value => "'" + value.replaceAll("'", "'\\''") + "'";
let result = await tools.exec_command({
  cmd: argv.map(quote).join(" "), tty: true,
  yield_time_ms: 1000, max_output_tokens: 1500
});
while (result.session_id) {
  result = await tools.write_stdin({
    session_id: result.session_id, chars: "",
    yield_time_ms: 300000, max_output_tokens: 1500
  });
}
text(result);
```

On a cell ID, call `functions.wait` with `yield_time_ms: 43200000` and a
compact output budget without returning a final answer.

**Qualification boundary**: Short awake-host waiting (zero idle model calls,
intermediate saves staying blocked, single wakeup ≤2s on handback) is qualified
on macOS Codex Desktop (`functions.exec`/`functions.wait` + `exec_command`/
`write_stdin`). Overnight, sleep, app restart and native Windows remain
unqualified. Changed runtimes require a disposable end-to-end probe (early
outer yields are unqualified; run extended idle tests only on request).

## Intake, interruption and manual resume

Require exit 0, matching session ID and a newer `handed-back` event, then
reconcile `status --after CONSUMED_SEQUENCE`, persisting the consumed cursor
before dispatch under the preserved strategy (never dispatch twice on replay or
infer approval from handback).

On timeout, interruption or early yield, stop only the identified waiter and
verify its exit, leaving the review host and protections intact. After sleep or
restart, inspect durable state and command ownership.

When automatic resume is unavailable, state that decisions are saved and ask
the reviewer to reply `Resume the attended review` in the same chat after
**Finish and hand back**. Import offline exports explicitly; never substitute
recurring polling.
