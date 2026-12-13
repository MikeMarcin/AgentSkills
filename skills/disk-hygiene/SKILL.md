---
name: disk-hygiene
description: Audit disk use, prune or archive selected worktrees and artifacts, and check growth alerts.
disable-model-invocation: true
---

# Disk hygiene

Use Python 3.11+ with this skill's `scripts/disk_hygiene.py`. Read
[configuration and taxonomy](references/config-and-taxonomy.md) for setup,
APFS accounting, classification codes, salvage or cold storage. Keep machine
roots and archive destinations in personal config, repository patterns in
project config and credentials out of both.

## Diagnose

Run `scan --json` first, or `worktrees --json` for clutter alone. Scans
save a baseline unless given `--no-snapshot`. Use `--since 24h` or
`--since 7d` for deltas. On `config_missing`, preview `init-config --dry-run`
and establish the intended roots before writing with `init-config --write PATH`.
Never guess scan roots.

Report the returned sections in order.

1. Volume headroom, snapshots, growth and degraded liveness warnings.
2. Every registered worktree, including tiny, missing or clean merged entries,
   and unregistered orphans.
3. Durable reclaimables with both logical and reclaimable bytes.
4. Triage items, including dirty work and recommended archive candidates.
5. Bounded caches with sizes and cap advice only.
6. Structural fixes for duplicated caches and oversized builds.

## Prune or archive

Never delete directly. Exclude live-protected items and bounded caches.
Preview with `plan SELECTION --out FILE --json`. Choose only requested effects.

- `--tier safe-durable`, `--worktrees-only` or `--expired-salvage`.
  Merged branch deletion requires separate opt-in via `--delete-merged-branches`.
- For dirty or unmerged work use explicit `--salvage-worktrees ID`.
  Explain bundle expiry and exclusion of ignored files. Only use
  `--allow-dirty ID` for explicitly authorized loss of that work.
- `--archive-items ID` or `--archive-salvage` needs configured cold storage.
  Check build exclusions before using `--strip-builds`. Require destination
  verification before local removal. Find receipts with `archived --search TERM --json`.

Show ordered actions, set-level `estimated_reclaim_bytes`, shared-clone warnings
and `plan_hash`. Only after **explicit user approval of that exact hash** run
`apply --plan FILE --approve-plan HASH --json`. Respect per-target rechecks.
Report every applied, blocked or failed action.

## Watch

`watch --check --json` records a snapshot and checks headroom, growth and stale
worktrees without changing watched roots. Inspect alerts and quiet-window
suppression even on exit 0. `watch --render-schedule launchd|cron|prompt`
prints an opt-in template. Do not auto-install a schedule.
