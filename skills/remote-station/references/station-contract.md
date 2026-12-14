# Station contract

Defines station identity, naming, configuration, launch/reset, writer lease and
transports. Status, takeover and hooks live in [station control](station-control.md);
OS desktop automation probing lives in
[desktop capability checks](desktop-capability-checks.md); dispatching
envelopes and authority belong to the caller (e.g., `implement-rfc`'s
`references/remote-routing.md`).

## Terminology and configuration

- **Station**: one durable execution endpoint (one project, workstream, branch,
  dedicated checkout, OS environment and machine; no two writing stations share
  a checkout). **Endpoint**: bound Claude Remote Control session or Codex
  persistent task. **Controller**: device steering an endpoint (no separate
  write authority). **Driver**: the one controller dispatching turns at a time.
- **Config** (`.mask/skill-config/remote-station/station.json`, schema
  `remote-station.config.v1` / `schemas/station-config.schema.json`): validated
  by `scripts/station_config.py` (refuses missing, malformed or unknown keys;
  resolves from `--repo-root`, `REMOTE_STATION_PROJECT_ROOT` or invoking Git
  root — never the skill's physical path). Keys: `project`, `display_name`,
  `origin_repo_name`, `session_prefix`, `station_registry_doc`, `workstreams`
  (map of token → `branch` + optional `platform` `win|linux|mac`; must include
  `main`).
- **Naming**: `<project>-<workstream|role>-<platform>[-<machine>]` (lowercase,
  hyphenated; omit platform when the workstream itself is platform-bound;
  machine suffix required whenever >1 machine runs the same platform). Register
  every station in `station_registry_doc` before launch and never reuse a name
  for another checkout — duplicate names auto-variant silently, so identity and
  authority come from `.remote-station.json` + guard, not the label.

## Station identity file (`.remote-station.json`)

Untracked at the checkout root; validated by `schemas/remote-station.schema.json`
(schema `implement-rfc.remote-station.v2`; legacy
`aito.implement-rfc.remote-station.v2` is read-compatible without rewriting;
keep existing `implement-rfc.*` schema and Git-dir names frozen):

```json
{
  "schema": "implement-rfc.remote-station.v2",
  "station_id": "stn-8f2c41d0",
  "station": "<prefix>-<workstream>-linux",
  "project": "<project>",
  "workstream": "<workstream>",
  "environment": "wsl2",
  "branch": "<workstream branch>",
  "authority": "lane-commit",
  "codex": {"thread_id": "019c9e77-...", "thread_name": "<prefix>-<workstream>-linux", "cli_version": "0.151.0"},
  "claude": {"session_id": "session_0123..."}
}
```

- `station_id` and `codex.thread_id` are immutable across relaunches;
  `codex.thread_name` must equal `station` (contradicting `--machine` or live
  checkout branch/repo is a hard stop). `codex` may be `null` before
  provisioning (`--no-codex`).
- `claude.session_id` records the exact Remote Control session resumed via
  `--session-id` (never selected by worktree recency).
- `environment`: `macos` | `windows-native` | `wsl2` | `linux-native` (WSL2 is
  a Linux station, never native Windows).
- `authority`: `lane-commit` or `read-only-proof` (without push credentials,
  the station operates read-only regardless). Messages cannot rewrite this file.

## Launch and reset controls

Run `scripts/launch_remote_station.py` (or `launch_remote_station` /
`--repo-root`) with `python3` (Unix/WSL2) or `py -3` (native Windows). No flags
starts or resumes both runtimes under the writer lease.

| Option | Behavior |
|---|---|
| `--fresh` / `--fresh both` | Fresh context for enabled runtimes (keeps `station_id`, name, machine suffix) |
| `--fresh codex` | Archive validated idle Codex task and provision a replacement |
| `--fresh claude` | Clear saved Claude binding first, then start a new named session |
| `--no-claude` | Codex only (keep terminal open to hold the lease) |
| `--no-codex` | Claude only (retains saved Codex binding) |
| `--help-all` | Setup, pairing and troubleshooting flags |

- Skipping a service does not stop an already-running endpoint. Active or
  unrelated Codex tasks refuse (history is archived, never deleted; if Desktop
  holds an idle task's writer, archive it in Desktop and retry). Turn reads use
  a history-sized timeout.
- Claude launches as `claude remote-control --name NAME --spawn session` (a
  fresh session may not appear in peer lists until a controller connects;
  `--require-claude-resume` refuses without a saved `session_id`). Every Claude
  launch warns that replies are unconfirmed because the station cannot see
  whether the dispatcher's `~/.claude/settings.json` sets
  `"crossSessionInbound": "accept"` — confirm receipt before unattended use.
- Legacy `--fresh-station` discards `station_id`/machine suffix (refuses with
  strict Claude resume, `--no-server` or skipped service; prefer `--fresh`).
  Legacy `--new-codex-session` and `--new-claude-session` remain accepted.

## Writer lease (`scripts/station_lease.py`)

Holds an OS-level exclusive lock for the wrapped process lifetime (auto-released
on exit/crash; exits 75 with holder record if held; separate lock/sidecar so
Windows can read holder):
- `station-writer`: per-checkout git dir (all non-`main` workstreams).
- `project-integrator`: common git dir (`main` workstream — so on `main`, a
  free `station-writer` lock with held `project-integrator` lease is normal).
- Because the lease covers only wrapped writers and Codex tasks can outlive the
  supervisor, never edit a station checkout from an unwrapped session, and
  reconcile active writers before reuse.

## Transports and one-driver rule

- **Claude Code**: `claude remote-control --spawn session`; dispatched via
  `SendMessage` (details in [runtime compatibility](runtime-compatibility.md)).
- **Codex**: Persistent tasks provisioned locally via App Server (Unix:
  installer-managed daemon + WebSocket-over-stdio proxy; native Windows: Codex
  Desktop owns Remote via `codex app <checkout>` + short-lived standalone JSONL
  App Server for thread RPCs only, never `remoteControl/*`) with one
  non-mutating bootstrap turn + unsubscribe. Controllers dispatch via Codex App
  persistent-task operations matching exact host, name, checkout and `thread_id`
  (zero or duplicate matches refuse; `codex --remote` is diagnostic only).
- **One driver at a time**: No cross-provider turn mutex exists; concurrent
  Claude and Codex turns in one station are unsupported. Mobile/web controllers
  remain bound by the same single-writer and guard rules. An immediate Codex
  send acknowledgement is never the reply.
