---
schema: "implement-rfc.card.v1"
id: "ASK-0156"
title: "Stateless periodic watch and opt-in schedule templates"
status: "Done"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0155"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0005"}
acceptance: [{"criterion":"RFC-ASK-0026:AC07","outcome":"pass","revision":"1621ff212473778a4078bdc9b87c9e908b8e9c78","evidence":{"kind":"command","command":"python3 -B -m unittest discover -s skills/disk-hygiene/tests -p 'test_*.py' -v","detail":"19/19 tests passed including test_ac07_healthy_baseline_and_zero_workspace_mutations, test_ac07_all_thresholds_trigger_quiet_window_and_ignore_flag, and test_ac07_24h_baseline_percent_headroom_and_quiet_window_expiry: verified watch --check --json triggers alert:true on low_headroom (GiB & percent), rapid_growth (24h and previous snapshot baselines), and stale_worktrees (excluding live-protected worktrees), suppresses immediate covered re-runs via quiet_window_hours without duplicate alert records, supports --ignore-quiet-window and --text, and makes zero mutations inside watched roots."}},{"criterion":"RFC-ASK-0026:AC08","outcome":"pass","revision":"1621ff212473778a4078bdc9b87c9e908b8e9c78","evidence":{"kind":"command","command":"python3 -B -m unittest discover -s skills/disk-hygiene/tests -p 'test_*.py' -v","detail":"test_ac08_render_schedule_launchd_cron_prompt_never_touches_launch_agents passed: verified watch --render-schedule launchd outputs valid Apple XML parseable by plistlib.loads with StartInterval, RunAtLoad:false, no KeepAlive (non-daemon), and ProgramArguments referencing resolved disk_hygiene.py; verified cron and prompt templates and zero writes to ~/Library/LaunchAgents/."}}]
---

# Stateless periodic watch and opt-in schedule templates

## Scope and acceptance

Implement [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
AC07–AC08 in `skills/disk-hygiene/`:

- `watch --check --json` evaluating headroom floor, rapid growth delta, and stale
  worktree count thresholds with quiet-window deduplication and zero workspace mutations.
- `watch --render-schedule <launchd|cron|prompt>` emitting opt-in non-daemon
  schedule templates without writing to system scheduler directories.
- Fixture tests covering threshold triggers, quiet window and valid plist output.
