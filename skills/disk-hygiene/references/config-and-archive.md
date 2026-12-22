# Config, cold archive and watch

Machine paths never live inside the skill package. Inspect all default keys and
numeric thresholds live via `disk_hygiene.py init-config --dry-run`.

## Personal (`disk-hygiene.config.v1`) and project (`disk-hygiene.project.v1`) config

- **Resolution**: `--config PATH` → `DISK_HYGIENE_CONFIG` →
  `~/.config/disk-hygiene/config.json`. Missing or malformed config exits 2
  with `{"ok": false, "error": {...}}` and writes nothing.
- **Key non-obvious personal fields**:
  - `repo_roots` deduplicate by `--git-common-dir` and cover every worktree
    registered to those repositories, wherever it lives. `worktree_roots` only
    locate unregistered leftovers; ordinary projects in one are never orphans.
  - `agent_log_roots` entries containing `metadata.json` with a missing
    `worktree_path`/`project_path` classify as `orphaned-agent-log`.
  - `protected_globs` always tag `live-protected`; `bounded_caches` hold
    `{name, path, tool, budget_bytes}` rules.
  - `watch` overrides inherit omitted thresholds from `thresholds`.
  - `cold_archive`: `null` or `{backend, target, require_mountpoint,
    strip_builds_default, min_free_bytes, ssh_options}` — **credentials
    (`password`, `token`, `secret`) are refused**.
- **Per-project config** (`<repo>/.mask/skill-config/disk-hygiene/project.json`,
  malformed files fail closed with `invalid_project_config`): optional
  `build_dirs`, `shareable_cache_patterns` (for `duplicated-worktree-cache`),
  `version_series_patterns` (regexes with named `(?P<series>...)` and integer
  `(?P<rev>\d+)` groups), plus per-repo duplicate/oversized build thresholds.

## Cold archive (`disk-hygiene.archive-manifest.v1` / `archive-index.jsonl`)

Backends:
- `mounted-path`: target `"/Volumes/<share>/archive"` or `{path}` — verifies
  non-root mountpoint (when `require_mountpoint: true`), writability and free
  space before copying.
- `rsync-ssh` / `ssh-tar`: target `"<host>:<remote_root>"` or
  `{host, remote_root}` — preflights SSH reachability and remote headroom,
  transfers via `rsync` or streamed PAX tar over SSH, and verifies remote
  SHA-256 digests (via remote `python3` or `xargs -0` fallback) before removing
  local files.

Payload lands under `<archive_root>/<machine>/<YYYY-MM-DD>/<category>/<slug>/`
with `manifest.json`, recorded in `archive_index_path` for `archived --search`.
Any preflight, transfer or checksum failure aborts without touching the local
source. `local_removal_failed` means the verified archive exists at the URI in
the message but the local copy may be partly deleted. It has no index entry.

## Periodic watch

`watch --check --json` runs a read-only scan, saves one snapshot, evaluates
`low_headroom`, `rapid_growth` and `stale_worktrees`, deduplicates alerts
within `quiet_window_hours` in `watch-state.json` / `watch-alerts.jsonl`, exits
`0` and modifies nothing in watched roots. `watch --render-schedule
launchd|cron|prompt` prints opt-in non-daemon templates (`StartInterval`, no
`KeepAlive`) to stdout without installing anything.
