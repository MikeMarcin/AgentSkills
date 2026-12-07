---
name: disk-hygiene
description: Diagnose agentic disk usage, worktree sprawl, APFS clone sharing, growth deltas and duplicated per-worktree caches through a read-only deterministic CLI. Use when investigating low disk space, overnight growth, stale or tiny Git worktrees, build clutter, or repeated dependency caches.
---

# Disk hygiene

Run the bundled stdlib script beside this `SKILL.md` (`<skill>/scripts/disk_hygiene.py`,
Python 3.11+) before inspecting folders by hand or suggesting cleanup. Keep machine
paths in personal config (`~/.config/disk-hygiene/config.json`, `--config PATH`, or
`DISK_HYGIENE_CONFIG`) and repository-specific patterns in optional
`<repo>/.mask/skill-config/disk-hygiene/project.json`.

Before writing or modifying personal/project config or interpreting APFS clone fields
and classification reason codes, read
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

Done when every section above reflects the actual CLI output and zero watched-root
files were modified.

## Hard safety boundaries

- Treat `live-protected` items (running process CWDs, locked Git worktrees,
  recent-activity entries, pinned globs) as untouchable; report their `reason_codes`
  and exclude them from cleanup recommendations.
- Manage `bounded-cache` items through size caps (`cap_advice`), never by recommending
  a cache wipe.
- Never run ad-hoc `rm -rf` or mutate watched workspaces from this read-only diagnosis
  workflow.
