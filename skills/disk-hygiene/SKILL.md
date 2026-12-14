---
name: disk-hygiene
description: Audit disk use, prune or archive selected worktrees and artifacts, and check growth alerts.
disable-model-invocation: true
---

# Disk hygiene

Use Python 3.11+ with this skill's `scripts/disk_hygiene.py`. Keep machine
roots and archive destinations in personal config, repository patterns in
project config and credentials out of both.
- Read [APFS sizing and taxonomy](references/taxonomy.md) when interpreting
  clone accounting, classification codes, liveness or salvage/apply checks.
- Read [config, cold archive and watch](references/config-and-archive.md) when
  initializing/editing config, offloading to cold storage or setting up watch.

## Diagnose

Run `scan --json` (or `scan --out /tmp/scan.json --json --compact` / `--text`
to keep large scan JSON out of context and reuse it via `plan --from-scan`), or
`worktrees --json` for clutter alone. Scans save a baseline unless given
`--no-snapshot`; use `--since 24h` or `--since 7d` for deltas. On
`config_missing`, preview `init-config --dry-run` and confirm intended roots
before `init-config --write PATH`. Never guess scan roots.

Report the returned sections in order:
1. Volume headroom, snapshots, growth and degraded liveness warnings.
2. Every registered worktree (including tiny, missing or clean merged) and
   unregistered orphans.
3. Durable reclaimables with both logical and reclaimable bytes.
4. Triage items, including dirty work and recommended archive candidates.
5. Bounded caches with sizes and cap advice only.
6. Structural fixes for duplicated caches and oversized builds.

## Prune or archive

Never delete directly. Exclude live-protected items and bounded caches.
Preview with `plan [--from-scan SCAN.json] SELECTION --out FILE --json`:
- `--tier safe-durable`, `--worktrees-only`, `--expired-salvage` or explicit
  `--items ID...`. Merged branch deletion requires separate opt-in via
  `--delete-merged-branches`.
- For dirty or unmerged worktrees, use `--salvage-worktrees ID...` (explain
  bundle expiry and exclusion of ignored files). Use `--allow-dirty ID...`
  only for explicitly authorized loss of that work.
- `--archive-items ID...` or `--archive-salvage` requires configured cold
  storage. Check build exclusions (`--strip-builds` / `--no-strip-builds`) and
  require remote/mountpoint verification before local removal. Search past
  offloads with `archived --search TERM --json`.

Show ordered actions, set-level `estimated_reclaim_bytes`, shared-clone
warnings and `plan_hash`. Only after **explicit user approval of that exact
hash**, run `apply --plan FILE --approve-plan HASH --json`. Respect per-target
rechecks and report every applied, blocked or failed action.

## Watch

`watch --check --json` records a snapshot and checks headroom, growth and stale
worktrees without changing watched roots. Inspect alerts and quiet-window
suppression even on exit 0. `watch --render-schedule launchd|cron|prompt`
prints an opt-in template; never auto-install a schedule.
