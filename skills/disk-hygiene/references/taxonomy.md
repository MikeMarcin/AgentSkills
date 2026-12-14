# APFS sizing, classification taxonomy and safety contracts

## APFS clone-aware sizing

- `logical_bytes`: hardlink-deduplicated allocated bytes (counts APFS clones per copy).
- `private_bytes`: bytes uniquely owned inside the target.
- `shared_clone_bytes`: clone extents also referenced outside the target
  (`count < refcnt`) — **will not be freed** by removing only this target.
- `reclaimable_bytes`: `private_bytes` plus one copy of each clone group whose
  entire reference count (`count == refcnt`) lives inside the target.
- `sizing_mode`: `apfs-clone-aware` (macOS APFS), `posix-blocks` (other POSIX)
  or `logical-fallback`.

## Classification taxonomy

| Classification | Typical reason codes | Meaning |
|---|---|---|
| `durable-reclaimable` | `worktree-missing-prunable`, `worktree-merged-clean`, `orphan-worktree-dir`, `idle-build-dir`, `superseded-version-series`, `expired-salvage`, `orphaned-agent-log` | Dead or superseded usage whose removal frees space without immediate refill churn. |
| `needs-triage` | `worktree-dirty`, `worktree-unmerged`, `duplicate-origin-clone`, `staging-unclassified`, `historical-artifact`, `active-salvage`, `historical-agent-log` | Needs explicit human decision; sets `archive_recommended: true` on eligible items when `cold_archive` is configured. |
| `bounded-cache` | `bounded-shared-cache`, `cache-over-budget`, `cache-uncapped` | Shared cache managed by size cap (`cap_advice`), never `durable-reclaimable`. |
| `live-protected` | `active-process-cwd`, `git-worktree-locked`, `recent-activity-grace-window`, `pinned-protected-glob` | Hard-excluded from cleanup recommendations. |

## Liveness, plan, apply and salvage contracts

- **Liveness**: Active process CWDs protect both ancestors and descendants; if
  CWD inspection fails, `liveness.liveness_degraded: true` and a warning are
  emitted rather than assuming targets are idle. Locked Git worktrees (and
  their build dirs) and entries modified within `recent_activity_minutes` are
  protected.
- **Plan (`disk-hygiene.plan.v1`)**: `plan_hash` hashes canonical ordered
  actions and `(st_dev, st_ino, kind)` identities. `estimated_reclaim_bytes`
  combines selected targets' clone groups (externally shared extents credit 0
  with a warning; fully selected groups credit once).
- **Apply (`disk-hygiene.apply.v1`)**: Requires `--approve-plan HASH` matching
  the recomputed hash. Before each action, re-verifies watched-root
  containment, symlink-parent escapes, target identity, live protection,
  bounded-cache exclusion and Git/expiry preconditions, failing closed per
  target.
- **Salvage (`disk-hygiene.salvage-manifest.v1`)**: `salvage-and-remove-worktree`
  writes `commits.bundle`, `working-tree.patch`, non-ignored `untracked.tar.gz`
  and `manifest.json` (`expires_at = created_at + salvage_ttl_days`), verifying
  every SHA-256 before removing the worktree.
