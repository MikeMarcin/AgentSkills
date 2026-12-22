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

One parallel walk per scan answers every overlapping target. APFS private size
is queried only for files flagged as possibly sharing blocks, or for all files
when the volume has snapshots. Nothing is cached between runs: no cheap signal proves a subtree
unchanged, because editing a file does not touch its directory.

## Classification taxonomy

| Classification | Typical reason codes | Meaning |
|---|---|---|
| `durable-reclaimable` | `worktree-missing-prunable`, `worktree-merged-clean`, `orphan-worktree-dir`, `idle-build-dir`, `superseded-version-series`, `expired-salvage`, `orphaned-agent-log` | Dead or superseded usage whose removal frees space without immediate refill churn. |
| `needs-triage` | `worktree-dirty`, `worktree-unmerged`, `worktree-status-unknown`, `duplicate-origin-clone`, `staging-unclassified`, `historical-artifact`, `active-salvage`, `historical-agent-log` | Needs explicit human decision; sets `archive_recommended: true` on eligible items when `cold_archive` is configured. |
| `bounded-cache` | `bounded-shared-cache`, `cache-over-budget`, `cache-uncapped` | Shared cache managed by size cap (`cap_advice`), never `durable-reclaimable`. |
| `live-protected` | `active-process-cwd`, `git-worktree-locked`, `recent-activity-grace-window`, `pinned-protected-glob` | Hard-excluded from cleanup recommendations. |

`plan_blocked_by` on an item means `plan` will refuse it (bulk selectors skip
it); `plan_fix` says what to change first.

## Orphan evidence

An unregistered directory under a worktree root is an orphan only with proof:

- `stale-worktree-missing-admin-dir` / `stale-worktree-invalid-admin-dir`: its
  `.git` *file* names a `<repo>/.git/worktrees/<name>` that is gone or a husk.
- `empty-worktree-stub`: it holds no files at all.

Roots are searched one container deep (`<root>/<id>/<repo>`). Everything else
is listed in `unverified_worktree_dirs` with a reason (`standalone-repository`,
`registered-to-another-repository`, `moved-or-copied-worktree`,
`gitdir-unreachable`, `git-file-is-not-a-worktree`, `no-worktree-evidence`) and
has no item id, so no plan can select it. Run `git worktree repair` for a moved
worktree.

## Liveness, plan, apply and salvage contracts

- **Liveness**: Active process CWDs protect both ancestors and descendants,
  with one boundary: a CWD in a checkout does not protect a linked worktree
  registered to the same repository and nested below it
  (`<repo>/.claude/worktrees/*`). A CWD inside that worktree still protects the
  worktree and its build dirs. `protected_by` names each PID, command, CWD,
  lock, pin or expiry. If CWD inspection fails, `liveness.liveness_degraded: true` and a warning are
  emitted rather than assuming targets are idle. Locked Git worktrees (and
  their build dirs) and entries modified within `recent_activity_minutes` are
  protected.
- **Containment**: Targets must be inside a watched root, or be (or be inside) a
  linked worktree that Git registers to a repository under `repo_roots`,
  wherever it lives. No target may contain another registered checkout (cold
  archive, which keeps a verified copy, excepted); remove the inner worktree
  first.
- **Plan (`disk-hygiene.plan.v1`)**: With `--from-scan`, every candidate's
  liveness, Git state and size are re-evaluated; `reclassified` lists changes.
  Items that went idle join bulk selections, and items that became dirty or
  live drop out. `plan_hash` hashes canonical ordered
  actions and `(st_dev, st_ino, kind)` identities, plus `remove_if_empty` parents. `estimated_reclaim_bytes`
  combines selected targets' clone groups (externally shared extents credit 0
  with a warning; fully selected groups credit once).
- **Apply (`disk-hygiene.apply.v1`)**: Requires `--approve-plan HASH` matching
  the recomputed hash. Before each action, re-verifies watched-root
  containment, symlink-parent escapes, target identity, live protection,
  bounded-cache exclusion, orphan evidence and Git/expiry preconditions, failing
  closed per target. An unanswered `git status` blocks rather than reads as
  clean. After removing a worktree or orphan, removes the approved
  `remove_if_empty` parents that are empty, never the worktree root itself. An
  orphan inside a registered checkout is removable only below a worktree
  container (`<repo>/.claude/worktrees`, `<repo>/.codex/worktrees` or a
  configured root).
- **Salvage (`disk-hygiene.salvage-manifest.v1`)**: `salvage-and-remove-worktree`
  writes `commits.bundle`, `working-tree.patch`, non-ignored `untracked.tar.gz`
  and `manifest.json` (`expires_at = created_at + salvage_ttl_days`), verifying
  every SHA-256 before removing the worktree.
