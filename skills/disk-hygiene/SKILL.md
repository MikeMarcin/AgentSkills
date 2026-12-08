---
name: disk-hygiene
description: Diagnose agentic disk usage, worktree sprawl, APFS clone sharing, growth deltas and duplicated per-worktree caches, run hash-approved guarded pruning, Git-native worktree decluttering, compact TTL salvage, and fail-closed cold-archive offloading, and run stateless threshold watch checks or render opt-in schedule templates through a deterministic CLI. Use when investigating low disk space, overnight growth, stale or tiny Git worktrees, build clutter, repeated dependency caches, archiving cold artifacts, or configuring periodic disk-hygiene alerts.
---

# Disk hygiene

Run the bundled stdlib script beside this `SKILL.md` (`<skill>/scripts/disk_hygiene.py`,
Python 3.11+) before inspecting folders by hand or suggesting cleanup. Keep machine
paths and optional `cold_archive` destinations in personal config
(`~/.config/disk-hygiene/config.json`, `--config PATH`, or `DISK_HYGIENE_CONFIG`) and
repository-specific patterns in optional `<repo>/.mask/skill-config/disk-hygiene/project.json`.

Before writing or modifying personal/project config or interpreting APFS clone fields,
classification reason codes, salvage manifests, or cold-archive config, read
[config and taxonomy](references/config-and-taxonomy.md).

## Diagnose disk usage and worktree clutter

1. Run the read-only inventory scan:

   ```sh
   python3 -B <skill>/scripts/disk_hygiene.py scan --json
   ```

   Pass `--no-snapshot` when you do not want to record a new baseline, or
   `--since 24h` / `--since 7d` to compare against an older snapshot. For a
   worktree-only pass, run `worktrees --json`.

2. If the CLI returns `error.code == "config_missing"`, stop and onboard the user's
   machine roots rather than scanning arbitrary host paths:

   ```sh
   python3 -B <skill>/scripts/disk_hygiene.py init-config --dry-run
   python3 -B <skill>/scripts/disk_hygiene.py init-config --write ~/.config/disk-hygiene/config.json
   ```

3. Present the report in this order, accounting for every section returned by the scan:
   - **Headroom and growth deltas:** volume free/total bytes, APFS local snapshot
     count, and top growing roots/categories from `deltas` (plus `liveness.warnings`
     if `liveness.liveness_degraded` is true).
   - **Worktree and orphan declutter table:** every registered worktree from
     `worktrees` regardless of byte size (including 0-byte and tiny `MERGED, CLEAN`
     or `MISSING` entries) plus unregistered `orphans`.
   - **Durable reclaimables (`durable-reclaimable`):** report `reclaimable_bytes`
     alongside `logical_bytes` so APFS clones are never double-counted.
   - **Triage and cold-archive candidates (`needs-triage`):** dirty/unmerged
     worktrees, duplicate clones, and historical/staging items; call out items with
     `archive_recommended: true` as offload candidates rather than permanent deletes.
   - **Bounded caches (`bounded-cache`):** report size and `cap_advice` only.
   - **Structural findings (`structural_findings`):** repeated per-worktree caches
     and oversized build dirs presented as upstream configuration fixes.

## Guarded prune, worktree declutter, salvage and cold-archive offload

Never delete files directly with `rm -rf`. Every mutation goes through two-phase
`plan` → user review → `apply --approve-plan <plan_hash>`:

1. Preview a deterministic, hash-locked plan (read-only):

   ```sh
   python3 -B <skill>/scripts/disk_hygiene.py plan --tier safe-durable --out /tmp/dh-plan.json --json
   python3 -B <skill>/scripts/disk_hygiene.py plan --worktrees-only --delete-merged-branches --out /tmp/dh-wt.json --json
   python3 -B <skill>/scripts/disk_hygiene.py plan --salvage-worktrees <ITEM_ID> --out /tmp/dh-salvage.json --json
   python3 -B <skill>/scripts/disk_hygiene.py plan --expired-salvage --out /tmp/dh-reap.json --json
   python3 -B <skill>/scripts/disk_hygiene.py plan --archive-items <ITEM_ID> --strip-builds --out /tmp/dh-archive.json --json
   python3 -B <skill>/scripts/disk_hygiene.py plan --archive-salvage --out /tmp/dh-archive-salvage.json --json
   ```

   Review the ordered `actions`, set-level APFS `estimated_reclaim_bytes` (plus any
   shared-clone warnings), and `plan_hash` with the user before applying.

2. Apply only after explicit user approval of the exact `plan_hash`:

   ```sh
   python3 -B <skill>/scripts/disk_hygiene.py apply --plan /tmp/dh-plan.json --approve-plan <PLAN_HASH> --json
   ```

   `apply` verifies `plan_hash` and re-checks every safety precondition immediately
   before each action (liveness, Git lock, dirty/merged status, watched-root
   containment, symlink escape, and `(st_dev, st_ino)` identity). Failed preconditions
   block that target without deleting anything.

- Clean merged and `MISSING` worktrees use Git-native `git worktree prune` and
  `git worktree remove` (with opt-in safe `git branch -d`, never `-D`).
- Dirty or unmerged worktrees are refused unless explicitly selected via
  `--salvage-worktrees <ID>` (writes verified `commits.bundle`, `working-tree.patch`,
  non-ignored `untracked.tar.gz`, and `manifest.json` with `expires_at` TTL before
  removal) or explicit `--allow-dirty <ID>`.
- `archive-and-remove` requires `cold_archive` in personal config (`rsync-ssh`,
  `ssh-tar` for SSH hosts with rsync disabled, or `mounted-path` with mountpoint +
  free-space preflight), copies with optional
  `--strip-builds`, verifies destination `manifest.json` SHA-256 checksums before
  removing local files (failing closed with local files intact on any error), and
  appends to `archive-index.jsonl`. Search archived items with:

  ```sh
  python3 -B <skill>/scripts/disk_hygiene.py archived --search <TERM> --json
  ```

Done when every applied/blocked/failed action is reported from actual CLI output.

## Stateless periodic watch and opt-in schedule templates

Catch overnight growth and worktree clutter early without installing a persistent daemon:

```sh
python3 -B <skill>/scripts/disk_hygiene.py watch --check --json
python3 -B <skill>/scripts/disk_hygiene.py watch --render-schedule launchd
python3 -B <skill>/scripts/disk_hygiene.py watch --render-schedule cron
python3 -B <skill>/scripts/disk_hygiene.py watch --render-schedule prompt
```

- `watch --check --json` runs a read-only scan, saves one snapshot, and evaluates
  `low_headroom`, `rapid_growth` (vs ~24h or previous snapshot), and
  `stale_worktrees` (idle `MERGED, CLEAN` + `MISSING`, excluding `live-protected`).
- Quiet-window deduplication suppresses duplicate alerts within `quiet_window_hours`
  (`suppressed_by_quiet_window: true`, pass `--ignore-quiet-window` to override).
  Exits `0` on healthy or alerted checks and modifies zero files inside watched roots.
- `watch --render-schedule <launchd|cron|prompt>` prints an opt-in non-daemon
  template to stdout (raw Apple XML plist for `launchd`, commented crontab line, or
  `/schedule` prompt) without writing to `~/Library/LaunchAgents/` or OS schedulers.

## Hard safety boundaries

- Treat `live-protected` items (running process CWDs, locked Git worktrees,
  recent-activity entries, pinned globs) as untouchable; `plan` and `apply` hard-refuse
  them with no override.
- Manage `bounded-cache` items through size caps (`cap_advice`); `plan` and `apply`
  hard-refuse deleting them.
- Never store credentials in `cold_archive` config; reuse existing OS or SSH auth.
- Never run ad-hoc `rm -rf`, bypass `plan_hash` approval, or auto-write OS scheduler
  files (`~/Library/LaunchAgents/`).
