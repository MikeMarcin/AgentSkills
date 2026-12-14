# Managed station control

Use this guide for station status, ownership transfer (`takeover`) or hook
removal. Station hooks are **inactive by default** (including existing hook
commands without flags); blocking hooks require explicit `--enforce` and follow
[hook enforcement](hook-enforcement.md).

## Commands

Run from anywhere in the consumer checkout via `launch_remote_station`, the
project wrapper, or `.agents/skills/remote-station/scripts/launch_remote_station.py`
(`py -3` on Windows; underlying `scripts/station_control.py` takes an explicit
`--repo-root /abs/consumer`):

```sh
launch_remote_station status --json
launch_remote_station status --observe-runtime --json
launch_remote_station takeover --json
launch_remote_station hooks status
launch_remote_station hooks off --dry-run
launch_remote_station hooks off
```

- `status` reports endpoint identity, generation, OS supervisor lease, stale
  holder record, activity and pending recovery. `--observe-runtime` attaches
  only to an existing owner proxy (starts no daemon, App Server or model turn).
  An unavailable proxy, `notLoaded` task, old metadata or free lease never
  proves a writer stopped.
- `hooks off` removes only station guard commands from `.codex/hooks.json`,
  preserving unrelated hooks/settings (reload host hooks afterward). Hook
  inspection/removal requires neither a valid station binding nor MASK
  readiness, and never stops a writer or transfers ownership.
- **Continue the current endpoint**: ordinary authorized turns on the recorded
  Codex task continue under its held supervisor lease without takeover,
  retirement, a new chat or Ctrl+C. Validate station identity, checkout, lease
  and work envelope; invoke `takeover` only when transferring to another
  endpoint or local mode. Both `implement-rfc.remote-station.v2` and legacy
  `aito.implement-rfc.remote-station.v2` are read-compatible without rewriting
  registry bytes; other Codex-bound markers refuse.

## Takeover, stop evidence and recovery

A direct owner instruction such as "resume this work here" authorizes the
scoped stop and transfer — run `takeover --json` (defaults to `--mode local
--stop-previous`) without asking the owner to repeat authorization.

- **Automatic stop proof**: `takeover` fences recorded endpoints first. On
  supported managed-owner proxies it validates exact task/checkout, interrupts
  active turns, terminates only the task's complete background terminal
  inventory and waits for quiescence. New POSIX supervisors expose a loopback
  stop control to stop their own child process group and record a receipt (no
  helper kills a sidecar PID; untracked detached commands still need manual
  observation). A standalone App Server cannot release Desktop's writer via
  `thread/unsubscribe`. Legacy supervisors and native Windows lack group-stop
  control and report the owning terminal's Ctrl+C step.
- **Manual stop confirmation**: When stop cannot be proved, follow the
  returned steps on the owning host (stop active turns, background/detached
  commands and the supervisor holding the lease). Only after **actually
  observing** those stops, rerun `takeover --confirm-runtime-stopped --json`
  (an instruction to resume authorizes stopping; it is not an observation that
  stopping succeeded). Keep writes deferred until proof is recorded.

## Durable ownership and returning to managed mode

The checkout's Git directory stores lifecycle generations, retired endpoint IDs,
transfer state and stop receipts; `.remote-station.json` retains identity and
history. Takeover never modifies repo files, dirty edits, branch, checkpoints,
strategy or pending acceptance. Transfers serialize with an OS lock and are
idempotent (interrupted transfers reuse durable receipts/obligations). Never
erase state or locks to work around a managed identity mismatch — restore the
recorded registry.

To manage the checkout again, launch with `--fresh` (retains old revocations;
never archives chat history). If a takeover is still pending, `--fresh` retries
it (or `--fresh --confirm-runtime-stopped` after observing manual stops); normal
or partial-context launches leave a pending transfer intact.
