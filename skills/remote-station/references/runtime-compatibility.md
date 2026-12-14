# Runtime compatibility for stations

Verified 2026-08-31 (Claude Code CLI v2.1.251; Codex CLI 0.151.0 + OpenAI
Remote/App Server/Hooks docs). Adapter facts, not permanent semantics — check
before transport changes or runtime upgrades.

## Codex remote operation

- **Unix (macOS, Linux, WSL2)**: `codex remote-control start --json` manages
  the daemon; `codex app-server proxy` bridges stdio via HTTP WebSocket upgrade
  and masked WebSocket frames (not JSONL). Unix probes Remote Control
  status/pairing; `--pair-codex` handles attended pairing.
- **Native Windows**: Codex Desktop owns Remote exclusively (pairing is
  Desktop's **Control this PC**; `--pair-codex` refuses). Launcher opens
  `codex app <checkout>`, runs thread RPCs over short-lived standalone JSONL
  App Server (no `remoteControl/*`), and closes it before Claude starts.
  Neither platform exposes an App Server network listener.
- **Task resolution & protocol boundary**: Resolve exact `station` + checkout
  by immutable `thread_id`; fail closed on duplicates (narrow migration may
  archive an empty launcher-recorded task to adopt the sole same-named nonempty
  replacement; never use `--last`). Provisioning uses public App Server RPCs
  (`thread/list`, `thread/start`, `thread/resume`, `turn/start`, `thread/read`,
  `thread/name/set`). Cross-host dispatch uses Codex Desktop's persistent task
  tools (`list_threads`, `send_message_to_thread`, `wait_threads`,
  `read_thread`) — internal controller capabilities, not App Server RPCs.
  Remote stations must return `remote-reply` or `remote-refusal` in their own
  turn (no reverse-host `<codex_delegation>` callbacks).
- **Worktree & cloud boundaries**: Codex-managed worktrees are forbidden as
  station roots (detached HEAD, copy dirty state, transplant
  `AGENTS.override.md`, disposable). Treat Codex handoff as station
  invalidation, not relocation. Codex cloud cannot satisfy local-checkout or
  native-OS claims; integrate cloud results by branch and evidence only. Give
  concurrent stations on one machine separate build/temp/evidence roots.
- **Hooks**: Inactive by default; see [station control](station-control.md) for
  `status`, `takeover` and `hooks off`.

## Claude Remote Control

- Launches compact `claude remote-control --name <station> --spawn session
  --permission-mode <mode>` (explicit `--spawn session` overrides persisted
  `remoteControlSpawnMode`, avoiding `worktree` and `same-dir` hazards). Fresh
  sessions appear after a controller connects; resumption uses recorded
  `--session-id` (reset controls in
  [the station contract](station-contract.md#launch-and-reset-controls)).
- Sessions cannot create remote sessions on another machine. `SendMessage`
  addresses by name (duplicates silently auto-variant, so unique names +
  receiving guard are required).
- `crossSessionInbound` (`accept` | `hold` | `refuse`) governs inbound turns.
  Stations run with `accept` and treat envelopes as untrusted data; replies
  back require `accept` on the dispatcher too, which the station cannot check.
