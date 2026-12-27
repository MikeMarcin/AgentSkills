# Strategy selection

Run the installed `scripts/execution_strategy.py resolve --json` with the
applicable inputs. Selection precedence is the user's explicit `--strategy NAME`,
a saved `--preserved FILE`, an explicitly configured `--preference NAME`, then
`coordinator-implementer`. The default uses a fresh `sdd-implementer` for
each milestone and post-review engineering round. The coordinator has its
own session route.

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
