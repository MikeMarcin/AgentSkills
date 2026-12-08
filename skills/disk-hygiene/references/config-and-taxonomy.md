# Configuration, APFS sizing and classification taxonomy

Reference for configuring `disk-hygiene` and interpreting its JSON output.

## Configuration separation

Machine paths never live inside the skill package.

### Personal config (`disk-hygiene.config.v1`)

Resolution order: `--config PATH`, `DISK_HYGIENE_CONFIG`, then
`~/.config/disk-hygiene/config.json`. Missing or malformed config fails closed with
exit code `2` and `{"ok": false, "error": {...}}`, writing nothing.

Key fields:

- `repo_roots`: directories searched for Git repositories (deduplicated by resolved
  `--git-common-dir`).
- `worktree_roots`: directories scanned for unregistered orphan worktree directories
  not present in any discovered repository's `git worktree list`.
- `staging_globs`, `historical_globs`: globs for release runs, staging drops, and
  historical artifacts (evaluated for versioned series and cold-archive hints).
- `agent_log_roots`: directories containing per-project agent session/log folders
  (entries carrying `metadata.json` with a missing `worktree_path`/`project_path`
  are classified as `orphaned-agent-log`).
- `bounded_caches`: array of `{name, path, tool, budget_bytes}` rules for shared
  compiler/package caches (for example `ccache`, `sccache`, Cargo, uv, pip, pnpm,
  Homebrew).
- `protected_globs`: user-pinned globs always tagged `live-protected`.
- `salvage_root`: directory holding compact salvage bundles with `manifest.json`
  (`expires_at` ISO-8601 timestamp).
- `snapshot_dir`: directory storing compact `disk-hygiene.snapshot.v1` JSON records.
- `cold_archive`: optional `null` or `{backend, target, require_mountpoint,
  strip_builds_default, min_free_bytes, ssh_options}` where `backend` is
  `"rsync-ssh"`, `"ssh-tar"` (target `"<host>:<remote_root>"`, or
  `{host, remote_root}`), or `"mounted-path"` (target `"/Volumes/<share>/archive"`,
  or `{path}`).
  Credentials (`password`, `token`, `secret`) are refused.
- `archive_index_path`: local JSONL ledger path (default
  `~/.local/state/disk-hygiene/archive-index.jsonl`) recording completed
  `archive-and-remove` offloads for `archived --search`.
- `thresholds`: `recent_activity_minutes` (60), `idle_build_days` (7),
  `salvage_ttl_days` (14), `duplicate_cache_threshold_bytes` (256 MiB),
  `oversized_build_threshold_bytes` (10 GiB), `min_free_gib` (100),
  `min_free_percent` (15), `max_daily_growth_gib` (25), `max_stale_worktrees` (5),
  `alert_quiet_hours` (6).
- `watch`: optional object overriding watch defaults (`min_free_gib`,
  `min_free_percent`, `max_daily_growth_gib`, `max_stale_worktrees`,
  `quiet_window_hours`, `interval_seconds` default `14400`, `state_path` default
  `<snapshot_dir>/../watch-state.json`, `alerts_log_path` default
  `<state_path_dir>/watch-alerts.jsonl`, `launchd_label` default
  `"io.agentskills.disk-hygiene.watch"`). Omitted keys inherit from `thresholds`.

### Optional per-project config (`disk-hygiene.project.v1`)

Placed at `<repo>/.mask/skill-config/disk-hygiene/project.json`. Malformed files
fail closed with `invalid_project_config`.

- `build_dirs`: additional build directory names or relative paths (e.g. `build/dev`).
- `shareable_cache_patterns`: relative cache paths checked across sibling worktrees
  for `duplicated-worktree-cache` structural findings (e.g. `build/.cpm-cache`).
- `version_series_patterns`: regexes with named groups `(?P<series>...)` and
  `(?P<rev>\d+)` identifying superseded artifact revisions.
- `duplicate_cache_threshold_bytes`, `oversized_build_threshold_bytes`: optional
  per-repository threshold overrides.

## APFS clone-aware sizing

Every sized target reports:

- `logical_bytes`: hardlink-deduplicated allocated bytes (counts APFS clones per copy).
- `private_bytes`: bytes uniquely owned by entries inside the target. On macOS APFS,
  queried via `getattrlist(2)` using `ATTR_FILE_ALLOCSIZE`, `ATTR_CMNEXT_PRIVATESIZE`,
  `ATTR_CMNEXT_CLONEID`, and `ATTR_CMNEXT_CLONE_REFCNT`.
- `shared_clone_bytes`: shared clone extent bytes that also exist outside the target
  (`count < refcnt`) and will NOT be freed if only this target is removed.
- `reclaimable_bytes`: `private_bytes` plus one copy of each APFS clone group whose
  entire reference count (`count == refcnt`) resides inside the target.
- `sizing_mode`: `"apfs-clone-aware"` on macOS APFS, `"posix-blocks"` on POSIX
  non-APFS filesystems, or `"logical-fallback"` when block counts are unavailable.

## Semantic classification taxonomy

Every classified item receives one primary `classification` and `reason_codes`:

| Classification | Typical reason codes | Meaning |
|---|---|---|
| `durable-reclaimable` | `worktree-missing-prunable`, `worktree-merged-clean`, `orphan-worktree-dir`, `idle-build-dir`, `superseded-version-series`, `expired-salvage`, `orphaned-agent-log` | Dead or superseded usage whose removal frees space without immediate refill churn. |
| `needs-triage` | `worktree-dirty`, `worktree-unmerged`, `duplicate-origin-clone`, `staging-unclassified`, `historical-artifact`, `active-salvage`, `historical-agent-log` | Requires an explicit human decision; sets `archive_recommended: true` on eligible cold/salvage items when `cold_archive` is configured. |
| `bounded-cache` | `bounded-shared-cache`, `cache-over-budget`, `cache-uncapped` | Shared cache managed by size cap (`cap_advice`), never classified `durable-reclaimable`. |
| `live-protected` | `active-process-cwd`, `git-worktree-locked`, `recent-activity-grace-window`, `pinned-protected-glob` | Hard-excluded from cleanup recommendations. |

## Liveness signals

- Active process CWDs are collected via `lsof -a -d cwd -Fn` (protecting both
  ancestors and descendants). If `lsof` is unavailable or fails, the report sets
  `liveness.liveness_degraded: true` and records a warning rather than silently
  claiming all targets are idle.
- Git worktree `locked` attributes protect the locked worktree and its build dirs.
- Entries modified within `recent_activity_minutes` are protected by the grace window.

## Plan, apply, salvage and cold-archive contracts

- **Plan (`disk-hygiene.plan.v1`):** `plan_hash` is a deterministic SHA-256 over
  canonical ordered actions and `(st_dev, st_ino, kind)` target identities.
  `estimated_reclaim_bytes` combines selected targets' APFS clone groups so extents
  shared externally credit `0` with a warning while fully-selected clone groups credit
  once.
- **Apply (`disk-hygiene.apply.v1`):** requires `--approve-plan <plan_hash>` matching
  the recomputed plan hash. Before each action, `apply` re-verifies watched-root
  containment, symlink-parent escapes, target identity, live protection, bounded-cache
  exclusion, and Git clean/merged/orphan/expiry preconditions, failing closed per
  target on any violation.
- **Salvage (`disk-hygiene.salvage-manifest.v1`):** `salvage-and-remove-worktree`
  writes `commits.bundle`, `working-tree.patch`, non-ignored `untracked.tar.gz`, and
  `manifest.json` (`expires_at` = `created_at + salvage_ttl_days`) and verifies every
  SHA-256 before removing the worktree.
- **Cold archive (`disk-hygiene.archive-manifest.v1` / `archive-index.jsonl`):**
  `archive-and-remove` writes to
  `<archive_root>/<machine>/<YYYY-MM-DD>/<category>/<item-slug>/` (`payload/` +
  `manifest.json`). Mounted-path destinations verify a non-root mountpoint (when
  `require_mountpoint: true`), writability, and free space; `rsync-ssh` and
  `ssh-tar` destinations preflight reachability and `df -Pk` headroom via SSH,
  transfer with `rsync -a --partial --checksum` or a streamed PAX tar over SSH,
  and verify remote SHA-256 checksums via `xargs -0` before removing local files. Any preflight, transfer, or checksum failure aborts without modifying
  the local source.
- **Periodic watch (`disk-hygiene.watch-check.v1` / `disk-hygiene.watch-schedule.v1`):**
  `watch --check --json` runs a read-only scan, saves one snapshot, evaluates
  `low_headroom`, `rapid_growth`, and `stale_worktrees`, records deduplicated alert
  state in `watch-state.json` / `watch-alerts.jsonl` (suppressing covered repeats
  within `quiet_window_hours`), exits `0`, and modifies nothing in watched roots.
  `watch --render-schedule <launchd|cron|prompt>` emits opt-in non-daemon templates
  (valid Apple XML plist via `plistlib` with `StartInterval` and no `KeepAlive`,
  commented crontab entry, or `/schedule` prompt) to stdout without writing to
  `~/Library/LaunchAgents/`.
