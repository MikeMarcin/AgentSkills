---
name: remote-station
description: Configure, launch, inspect or take over a checkout's persistent Claude and Codex station, including ownership guards and launch_remote_station.
---

# Remote station

Use the consumer checkout's `.agents/skills/remote-station/scripts/launch_remote_station.py`
with `python3` or native Windows `py -3`. If the pinned link is missing, report
it and restore it through authorized skill management. Never borrow another
checkout's link or station file. The recorded `station_id`, Codex
`thread_id` and Claude `session_id` in `.remote-station.json` identify the station.
Never pick by recency. Only one driver may dispatch a turn at a time. A free
lease or removed hook cannot establish that a writer stopped.

- **Status, guard, hooks or takeover** — Read [station control](references/station-control.md).
  Inspect `status --json` (optionally `--observe-runtime`). For status alone,
  stop there. Use takeover only for an authorized transfer. By default it
  stops the previous runtime and transfers to local work. Inspect
  `hooks status` before any requested change. Only when opt-in `--enforce` hook
  admission is active, read [hook enforcement](references/hook-enforcement.md).
- **Configure or launch** — Read [station contract](references/station-contract.md).
  Validate `.mask/skill-config/remote-station/station.json` with
  `scripts/station_config.py --repo-root ROOT --json`. Running the launcher
  without arguments starts or resumes both runtimes under the writer lease.
  Use `--help-all` for skips and resets.
  Confirm Claude replies reach the dispatcher before unattended use. The
  dispatching workflow owns task scope and authority. For OS desktop automation
  probing, read [desktop capability checks](references/desktop-capability-checks.md).
- **Install the command** — Preview `scripts/install_command.py --bin-dir DIR
  --dry-run --json`. Omit `--dry-run` to install the requested POSIX and
  Windows forwarders. This leaves PATH unchanged and starts no station.
- **Diagnose or modify** — Check [platform issues](references/platform-dead-ends.md)
  before provisioning or launcher changes and
  [runtime compatibility](references/runtime-compatibility.md) for upgrades.
  Preserve existing schema markers and Git-directory filenames.
  [Fixture tests](README.md#tests) cannot verify live pairing or cross-device delivery.
