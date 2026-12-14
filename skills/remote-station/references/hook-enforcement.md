# Hook enforcement (`--enforce`)

Station hooks are **inactive by default**; launcher and MASK setup never enable
them. Read this file only when blocking hooks were deliberately opted in with
`--enforce` on the guard command. Hooks are not a complete security boundary —
human instructions, supervisor leases, Git and board validation remain
authoritative.

## Delegated tool-output turns (v2 admission CLI)

Some Codex app versions deliver `send_message_to_thread` as a tool-output item
without triggering `UserPromptSubmit`. When a route lacks prompt admission,
make the first tool call an exact v2 admission request using plain flags in
this exact order (include only needed optional flags):

```sh
python3 -B "/absolute/consumer/.agents/skills/remote-station/scripts/station_task_admission.py" --task TASK_ID --station STATION --base BASE_SHA --authority lane-commit --reply-to CONTROLLER [--rfc-base RFC_BASE_SHA] [--rfc RFC-ID]... [--card CARD-ID]... [--reservation ID:AREA:FIRST..LAST:COMMIT]... [--expires TIMESTAMP]
```

On Windows, start with:
`py -3 -B "C:\absolute\consumer\.agents\skills\remote-station\scripts\station_task_admission.py" --task ...`

- Single spaces separate tokens; do not quote flag values. Repeat `--rfc`,
  `--card` and `--reservation` once per value (never comma-join, which
  PowerShell parses as an array). The station file supplies project, workstream
  and branch.
- Legacy v1 (`--envelope-base64 BASE64_JSON_ENVELOPE`, ~3× tokens) remains
  accepted for one compatibility release.
- Exact command constraints: one ordinary command with the quoted absolute
  helper path and ordered arguments — no shell prefix/suffix, `-c`, caller
  session/turn arg, unknown flag or envelope file. The helper's resolved path
  must match both the consumer's installed helper and the adjacent trusted
  guard helper (copied helpers have no admission authority).

## Admission verification, receipts and guarded recovery

- `PreToolUse` supplies session/turn identity and validates endpoint,
  lifecycle, project/origin/branch, held supervisor lease, expanded envelope,
  authority, ancestor base and expiry (caller-supplied identity or
  unknown/duplicate fields refuse; fenced `UserPromptSubmit` also works;
  independent readiness tasks may have empty RFC/card arrays).
- CLI output `admission: hook-controlled` alone is not proof of admission. The
  hook emits one line naming the admitted task, authority and 16-hex receipt
  ID. Later tools require that exact accepted session/turn pair and recheck
  expiry; a second request cannot replace authority in an admitted turn, and
  `Stop` clears authorization.
- Issue a fresh task ID for every request (including retries): receipts under
  the Git guard namespace persist past `Stop` and reject replay
  (`authority-exceeded` / "already used"). Limits: 16 KiB UTF-8 JSON / 21,848
  base64 chars, max 4,096 receipts per endpoint session (capacity exhaustion
  refuses; never delete receipts or relax hooks to continue).
- **Guarded recovery under `--enforce`**: Run recovery commands via the skill's
  entry script or the project's `scripts/launch_remote_station.py` wrapper (the
  guard does not trust `launch_remote_station` or legacy `implement-rfc`
  forwarders). Bounded inspection also permits `git -C ROOT status --short`,
  `git -C ROOT diff --no-ext-diff --no-textconv --stat`, `git -C ROOT log -5
  --oneline`, `git -C ROOT rev-parse HEAD` and `cat` of ≤5 regular checkout
  files (≤1 MiB each); shell suffixes, pipes, substitutions and interpreters
  refuse. Local mode permits ordinary new chats while retired endpoints remain
  fenced even if `.remote-station.json` is deleted or `codex` is null.
