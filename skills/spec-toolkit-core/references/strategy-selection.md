# Strategy selection

Run the installed `scripts/execution_strategy.py resolve --json` with the
applicable inputs. Selection precedence is the user's explicit `--strategy NAME`,
a saved `--preserved FILE`, an explicitly configured `--preference NAME`, then
`direct`. By default the current session does the work itself, including the
coordinator's part of [Attendance](attendance.md), and dispatches no agents.

When `implement-spec` has several RFCs or issues and nobody chose a strategy, it gives each to a fresh helper that
works it under `direct`. An explicit `direct` keeps everything in the current session.

Explicit `--strategy coordinator-implementer` keeps a separate coordinator
session and uses a fresh `sdd-implementer` for each milestone and
post-review engineering round. It suits long work with several milestones.
Use it only when the user, a saved run or a configured preference selects it.

Explicit `--strategy threaded` selects the experimental project-board
coordinator with one independent T3 thread and worktree per eligible card.
It requires separate launch authority. A safety restriction stops all
dispatch pending human review. Never retry or reroute denied work.

Keep topology separate from provider routes (`--routing FILE`), storage
(`workflow_preflight.py --mode project|personal`) and the older command
runner's direct/runner setting. Use the package catalog for supported recipes
and presets. The resolver reads passive descriptors and launches nothing.

Save the returned JSON with the continuation. It identifies the common contract
and selected recipe by path and fingerprint. Run preflight only for the selected
requirements. `configuration_complete` reports routing inputs. Track host
capability, configuration and observed serving separately.

For a strategy change or stale recipe fingerprint, reconcile writers and
effects before recording a new authorized segment. Carry forward open
obligations and deviations. Use the [study kit](strategy-study/README.md)
only for requested experiments. A manifest supplies no run authority.
