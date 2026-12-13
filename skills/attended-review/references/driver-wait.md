# Driver waiting

For legacy sessions, read the handoff steps, your host section and the
[intake procedure](#intake-interruption-and-manual-resume). Hosted sessions
use [hosted-poll](hosted-review.md#receive-hand-back).

## Share now, wait when idle

Before sharing, record checkout and revision, state and registry paths,
session ID, protected candidate versions and fingerprints, consumed event
cursor, driver, command and host identities privately. Keep those paths
consistent on every call. Present the full private link promptly.

Continue useful independent work within candidate protection. Reconcile
`status --after CONSUMED_SEQUENCE` at natural work boundaries. Avoid a
model polling loop. A blocking outer wait parks the coordinator even if
other work still needs integration.

When only human input remains, use automatic waiting on a qualified host.

1. Release engineering writers and checkpoint command ownership.
   Read status from the consumed cursor and verify the session. Reconcile
   decisions and any existing handback before advancing the durable cursor.
   Process an existing handback immediately.
2. Otherwise save the command and waiter identity and arm
   `wait --after CHECKED_SEQUENCE --kind handed-back` from that checked
   cursor. A handback racing the wait is still observable. Partial decisions
   save without ending the wait. Python watches local state. Only a qualified
   host can resume the driver.

## Claude Code

Arm the command through `Monitor` with `persistent: true` before ending the
turn. A plain background shell command's ten-minute lifetime is insufficient
for overnight review. Check the actual host.

## Antigravity (App and CLI)

Use manual resume until qualified. Test a single non-daemon background
`run_command` (`IsDaemon: false`) with `--timeout 43200` in a disposable
review. Verify the command lifetime, no idle model calls, intermediate
decisions leaving the waiter blocked and one reactive wakeup on handback.

## Codex with code-mode tools

On a matching qualified awake runtime keep the turn open on one pending
call. Substitute the selected paths and cursor in this POSIX example.
Native Windows needs its own qualified argument handling.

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

On a cell ID, call `functions.wait` for that cell with
`yield_time_ms: 43200000` and a compact output budget. Stay blocked without
a final answer. The inner loop adds no idle model calls. The 12-hour
timeout ends this wait once.

Changed runtimes require a disposable end-to-end probe before automatic
waiting. Include the outer wait. Check that intermediate decisions leave
it blocked, handback wakes it once and no idle model requests occur.
Record runtime, duration and latency, targeting two seconds or less to
return. Early outer yields are unqualified. Only run extended idle tests
on request.

### Recorded awake-runtime qualification

The observed stack was Codex Desktop with reported CLI `0.163.0-alpha.10.2`,
macOS 26.6.2 arm64, Python 3.14.7 and `functions.exec` / `functions.wait` /
`exec_command` / `write_stdin`, using the orchestration above. CLI version alone
does not identify the desktop build. Source was reviewed at
`38d0715610fa9255fdf990067c43b669c7d54191`; the attended-review runtime last changed
at `f52a273e4058ae58f420c19bc2d2370fe857610d`. Tailscale 1.102.3 carried the real
phone review.

| Observation | Result |
| --- | --- |
| Saved intermediate decision | Wait stayed blocked; handback followed 2.410406 seconds later |
| Handback and return | Exactly one new handback, expected session, waiter exit 0; return latency 0.1793 seconds |
| Blocked duration | Helper 43.392 seconds; outer call 32.604 seconds, with no early yield |
| Idle activity | No assistant activity or token-count usage events recorded during the blocked outer wait |
| Intake and cleanup | Session/fingerprints/cursor validated and consumed before dispatch; owned processes, Serve route and disposable fixture removed |

Handover and arming activity occurred before the blocked outer wait and is excluded
from the idle observation. This is a short awake-host qualification, reusable on
the matching stack; it establishes no overnight, sleep, app-restart or native
Windows guarantee. A prior extended test was interrupted without handback and
remains incomplete. Keep the host awake and its tool connection live.

## Intake, interruption and manual resume

Require exit 0, matching session ID and a newer `handed-back` event.
Read `status --after CONSUMED_SEQUENCE`. Reconcile candidate fingerprints,
verdicts, protections and task commands. Persist the consumed cursor before
dispatch under the preserved strategy. Never dispatch twice for a replayed
event or infer approval from handback.

On timeout, interruption or early yield, stop only the identified waiter
and verify its exit. Keep the review host and protections intact. After
sleep or restart inspect durable state and command ownership.

When automatic resume is unavailable, explain that decisions are saved and
ask the reviewer to send `Resume the attended review` in the same chat
after **Finish and hand back**. Resume from the saved session and cursor.
Import offline exports explicitly. Do not substitute recurring checks.
