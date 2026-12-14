# Desktop capability checks

A provisioned task and completed bootstrap prove task materialization, not
desktop automation capability. Keep the launcher's bootstrap turn and temporary
provisioning helper free of tool probes (bootstrap-only history is used to
recognize safe task migration). Probe capabilities in a normal turn of the
exact station task via its controller route.

- Before declaring computer use unavailable or asking the user to do UI work,
  read the installed computer-use skill for the station's OS, discover any
  deferred tools, and follow its initialization and recovery steps. A browser
  automation surface reporting no native apps proves only that surface's limit.
- If the Windows computer-use skill specifies `node_repl` with
  `import("@oai/sky")`, use its documented window inventory and capture APIs —
  browser-only `cua_repl` inventory, guessed native methods and custom helper
  executables are not substitutes.
- Run the smallest probe needed: enumerate windows, select a returned target
  and inspect its state (applying the OS skill's activation/refresh recovery
  for minimized/stale targets within authorized scope). Report exact task/host,
  runtime and outcome, distinguishing missing tool, package init failure,
  helper/pipe failure, empty inventory and single-window capture failure. Stop
  at the installed skill's recovery boundary and report remaining limits.
