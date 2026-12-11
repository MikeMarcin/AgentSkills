# Native role dispatch

Bind discovery and launch evidence to the current session, the physical checkout
and branch, and the role name, path and hash reported by preflight. A role file
supplies the configured route. The host supplies discovery and launch evidence.

- **Codex** uses a named selector such as `agent_type` on
  `collaboration.spawn_agent`. If the current selector is absent, the name is
  unavailable, or the launch fails, hold the assignment and start a **new thread
  on the same registered checkout and branch**. Reconnecting can resume the old
  configuration. If a Local Environment prepares files too late for discovery,
  prepare the checkout first and open it as an existing local project. CLI users
  can use MASK’s strict `mask launch --agent codex` entry point.
- **Claude Code** uses `Agent` with the exact role name as `subagent_type`.
  Its warning-only SessionStart hook can request `reloadSkills`.
- **Antigravity App and CLI** use `invoke_subagent` with the exact role name and
  the role’s configured model tier, including `inherit`. MASK’s `gemini` adapter
  launches the CLI with `agy`.

A selectable name proves discovery. When the tool accepts names without listing
them, an authorized call using the exact name can establish availability. Require
successful named launch and the child’s startup acknowledgement. Record the
child identity, its reported banner and any host-exposed effective route
separately. Claims about the served model or enforced permissions require host
evidence. After replacement of a loaded definition, use a fresh session unless
the host establishes that it reloaded the exact replacement.

If a fresh session still cannot launch the role, record the effective project
root, trust, client surface/build, exported selector and host error. Hold the
role-dependent work and preserve the selected strategy and route. A generic
spawn with a route override or copied prompt cannot satisfy named dispatch.
