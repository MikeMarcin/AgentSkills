---
id: "RFC-ASK-0026"
title: "Guarded pruning, worktree decluttering, salvage TTL and periodic watch"
status: "Implementing"
---

# Guarded pruning, worktree decluttering, salvage TTL and periodic watch

Part of the [agentic disk hygiene pack](assets/disk-hygiene-draft-v1/README.md)
(imported via [LIVE_IMPORT](assets/disk-hygiene-draft-v1.LIVE_IMPORT.md)). Builds
on the inventory, APFS-aware sizing and liveness model defined in
[RFC-ASK-0025](RFC-ASK-0025-disk-hygiene-inventory-and-diagnosis.md).
Cards: [ASK-0155](../issues/30-in-progress/ASK-0155-guarded-prune-plan-and-apply.md),
[ASK-0156](../issues/10-backlog/ASK-0156-periodic-watch-and-alerts.md),
[ASK-0157](../issues/10-backlog/ASK-0157-cold-archive-offload.md),
closeout [ASK-0158](../issues/10-backlog/ASK-0158-live-machine-validation-and-closeout-pruning.md).
Canonical live plan: [milestone-plan.json](plans/agentic-disk-hygiene/milestone-plan.json).
Decisions and terminology: [design record](assets/disk-hygiene-draft-v1/DECISIONS.md).

## Problem and grounded current behavior

Having a read-only audit alone still leaves two operational failures observed on
this host:

1. **Unsafe or incomplete manual cleanup creates both risk and "cleanup graveyards".**
   - Running ad-hoc `rm -rf` risks destroying live agent worktrees (9 locked
     `BetterPullReview` worktrees were actively compiling during the 2026-12-07
     audit) or leaving behind dangling Git worktree registrations (8 `MISSING`
     entries observed across `BetterPullReview` and `PlaceOfMind`).
   - Previous cautious cleanup passes copied entire dirty or retired worktrees
     into ad-hoc preservation directories (`~/.codex/retired-worktree-evidence`
     8.8 GiB, `~/Documents/worktree-cleanup-preserved-20261115/16` 1.1 GiB,
     `BetterPullReview.superseded-worktrees` 0.9 GiB) with no expiry, turning
     "safe cleanup" into 10.9 GiB of permanent clutter.
   - Moving multi-gigabyte build folders to macOS Trash does not free disk space
     until Trash is emptied, defeating emergency reclamation.
2. **Reactive-only pruning still hits the wall at < 20 GiB free.**
   Because parallel worktree builds can consume 150+ GiB in a single day, waiting
   until disk-full errors appear forces rushed cleanup. At the same time, `AgentSkills`
   rules explicitly forbid shipping a long-running background daemon
   ([AGENTS.md](../../AGENTS.md)).

The owner also requested leaving the current untouched host clutter intact so it can
serve as a live validation test of the completed skill.

## Proposed behavior and boundaries

### Two-phase guarded `plan` and `apply`

Extend `skills/disk-hygiene/scripts/disk_hygiene.py` with explicit plan/apply
subcommands modeled on MASK's dry-run hash approval pattern:

- **`plan --json`:** accepts a fresh scan (or `--from-scan PATH`) plus explicit
  selection filters (item IDs, `--tier safe-durable`, `--worktrees-only`,
  `--expired-salvage`, etc.) and writes a deterministic plan artifact containing:
  - `plan_hash` (SHA-256 over the canonical action list and target identities),
  - exact ordered actions (`git-worktree-prune`, `git-worktree-remove`,
    `remove-dir`, `remove-build-dir`, `salvage-and-remove-worktree`,
    `archive-and-remove`, `reap-expired-salvage`),
  - combined APFS clone-group `estimated_reclaim_bytes` across the whole selected
    set (so selecting all clones of a shared extent accurately reflects the freed
    bytes, while selecting one clone warns that 0 bytes will be freed), and
  - per-action safety preconditions (containment inside a configured watched root,
    no symlink parent escape, non-live status, Git clean/merged requirement).
- **`apply --plan PATH --approve-plan HASH --json`:** verifies `plan_hash` matches
  the plan file, then **re-evaluates every safety precondition immediately before
  executing each action**. If a target became `live-protected`, acquired new dirty
  files, lost its merged status, or changed identity/inode since `plan`, that action
  fails closed without deleting anything and records the reason in the JSON result.

### Hard refusal boundaries

`plan` and `apply` enforce non-negotiable guardrails:

- Never plan or execute deletion on `live-protected` items (no override flag).
- Never plan or execute deletion on `bounded-cache` items through normal prune
  (only cap-advice reporting).
- Never remove a symlink target outside configured watched roots (refuse symlink
  parent escapes and path traversal).
- Never silently remove a dirty or unmerged worktree: `git-worktree-remove` requires
  a clean merged worktree unless the user explicitly selects either a forced remove
  or `salvage-and-remove-worktree` by item ID.

### Tool-native worktree decluttering

Worktree cleanup uses Git-native operations rather than blind directory deletion:

- `MISSING` prunable entries execute `git -C <repo> worktree prune` (scoped/verified
  so only genuinely missing entries are pruned).
- Idle `MERGED, CLEAN` worktrees — including tiny or 0-byte worktrees — execute
  `git -C <repo> worktree remove <path>`. Removing a merged local branch is opt-in
  (`--delete-merged-branches`) and uses `git branch -d` (safe merged-only delete,
  never `-D`).
- Unregistered orphan directories inside configured worktree roots are verified not
  to belong to any registered worktree before removal.

### Compact salvage with explicit TTL

When the user chooses `salvage-and-remove-worktree` for a dirty or unmerged stale
worktree instead of copying the entire multi-GB tree:

- Create a timestamped directory under the configured `salvage_root` containing:
  1. `manifest.json` (`source_repo`, `source_path`, `branch`, `head_sha`,
     `created_at`, `expires_at` defaulting to `created_at + 14 days`, excluded
     build/ignored patterns, and artifact checksums),
  2. `commits.bundle` (`git bundle create` for unmerged commits when present),
  3. `working-tree.patch` (`git diff HEAD` for tracked modifications), and
  4. `untracked.tar.gz` (only non-ignored untracked files; never build outputs or
     caches).
- Only after salvage artifacts are written and verified does `apply` remove the
  worktree.
- Once `expires_at` passes, the RFC-ASK-0025 scanner automatically classifies the
  salvage directory as `durable-reclaimable` (`reap-expired-salvage`), preventing
  permanent cleanup graveyards. When a `cold_archive` destination is configured,
  salvage bundles may instead be offloaded via `archive-and-remove` rather than
  relying solely on local expiry.

### Cold-archive offload (`archive-and-remove`)

Much of the observed agentic footprint (~80–100 GiB across `~/Documents/Codex`,
`~/Downloads/Athens-*`, historical `~/.codex/sessions` and `~/.claude/projects`,
old salvage/evidence dirs, and generated images) consists of items the owner does
not want to destroy permanently yet does not need on the local SSD.

When an optional `cold_archive` destination is configured in personal config
(never hardcoded in the skill and carrying no stored credentials), `plan` and
`apply` support `archive-and-remove`:

- **Destination backends:** primary backend is `rsync` over SSH (LAN or
  Tailscale, reusing existing SSH/Tailscale auth with zero stored credentials) for
  resumable transfers, native `--exclude` build stripping, end-to-end checksum
  verification and immunity to macOS SMB sleep/mount drops; secondary backend
  supports a mounted filesystem path (e.g., external drive or `/Volumes/<share>`)
  with a strict mountpoint check (preventing writes into an unmounted directory
  under `/Volumes/`). Target host/path stays strictly in personal config, never
  hardcoded in the skill.
- **Fail-closed preflight:** before copying, verify the target is reachable, has
  sufficient free space for the payload, and — for mounted-path targets — resides
  on an actual mounted filesystem (preventing the macOS footgun of writing into an
  unmounted directory under `/Volumes/`).
- **Copy → verify → delete:** transfer into
  `<archive_root>/<machine>/<YYYY-MM-DD>/<category>/<item>/` with a `manifest.json`
  and SHA-256 / `rsync --checksum` verification. Remove the local copy **only
  after** destination verification succeeds; if the destination is offline,
  unmounted, low on space, or fails verification, fail closed for that action and
  leave local files untouched.
- **Optional build stripping (`--strip-builds`):** when archiving checkout or
  release-run directories, optionally exclude configured regenerable build and
  dependency directories (`build/`, `target/`, `node_modules/`, etc.) and record
  the excluded globs in `manifest.json` so multi-gigabyte object files are not
  copied over the network.
- **Local archive index:** append each completed archive record (`original_path`,
  `archived_at`, `archive_uri`, `bytes_freed`, `stripped_patterns`,
  `manifest_sha256`) to `~/.local/state/disk-hygiene/archive-index.jsonl`,
  queryable via `archived --search <term> --json`.

### Stateless periodic watch and opt-in scheduling

To prevent overnight disk surprises without violating the no-daemon rule:

- Add `watch --check --json` (read-only against user workspaces; writes one snapshot
  and evaluates alert rules).
- Alert conditions (all configurable in personal config):
  - **Low headroom:** free volume bytes below `min_free_gib` (default `100` GiB) or
    free percentage below `min_free_percent` (default `15%`).
  - **Rapid growth:** any watched root grew by more than `max_daily_growth_gib`
    (default `25` GiB) since the closest snapshot ~24 hours prior (or since the
    previous snapshot when < 24h exists).
  - **Stale worktree clutter:** idle `MERGED, CLEAN` + `MISSING` worktree count
    exceeds `max_stale_worktrees` (default `5`).
- `watch --check --json` returns exit code `0` with `alert: false` when healthy,
  or `alert: true` (with a compact summary of triggered rules, top growth deltas,
  and top durable reclaimables) and writes a deduplicated alert record to local
  state (quiet window default 6 hours so repeated triggers do not spam).
- Provide `watch --render-schedule <launchd|cron|prompt>` to emit an opt-in
  macOS `launchd` plist (`StartInterval` default 4 hours), crontab entry, or
  `/schedule` instruction snippet without automatically modifying system scheduler
  directories.

### Live-machine validation boundary

Because the owner intentionally kept this host's 2026-12-07 clutter untouched for
validation, closeout includes a real-machine dry-run and guided validation pass
against the owner's configured roots (recorded separately from automated fixture
tests) confirming that live worktrees and bounded caches are protected while real
stale worktrees, release runs, superseded series and old salvage are accurately
planned and reclaimed on explicit approval.

### Settled design decisions

All material choices are settled in [DECISIONS.md](assets/disk-hygiene-draft-v1/DECISIONS.md):

- **D1:** Permanent removal after `plan_hash` approval for approved
  `durable-reclaimable` targets (no OS Trash staging; use cold archive or salvage
  for anything worth retaining).
- **D3:** Stateless `watch --check --json` plus opt-in
  `watch --render-schedule <launchd|cron|prompt>` templates (never auto-writing
  `~/Library/LaunchAgents/`).
- **D4:** Opt-in compact source-only salvage bundle (`commits.bundle`,
  `working-tree.patch`, `untracked.tar.gz`, excluding builds) with 14-day local
  TTL or NAS cold-archive offload.
- **D6:** Primary `rsync` over SSH/Tailscale backend plus mounted-path backend
  with mountpoint guard; `--strip-builds` default on for checkout/release-run trees.

## Acceptance

- **AC01:** `plan --json` produces a deterministic `plan_hash` and accurate
  set-level APFS `estimated_reclaim_bytes` (crediting a cloned extent when all
  clones are in the plan and `0` when an external clone remains); `apply` refuses
  with nonzero exit and zero mutations when `--approve-plan` is missing or
  mismatched.
- **AC02:** If a planned target becomes `live-protected`, becomes dirty, or is
  replaced by a symlink escaping the watched root between `plan` and `apply`,
  `apply` fails closed for that target, deletes nothing unsafe, and reports the
  blocking precondition in JSON.
- **AC03:** `plan` and `apply` refuse deletion of `live-protected` items and
  `bounded-cache` items, and never drop dirty/unmerged worktrees without explicit
  per-item selection.
- **AC04:** Applying a worktree declutter plan against a fixture repository prunes
  `MISSING` worktrees via Git, removes clean merged worktrees (including a tiny/empty
  worktree), removes unregistered orphan worktree directories, and leaves live or
  unselected worktrees untouched.
- **AC05:** Selecting `salvage-and-remove-worktree` on a dirty unmerged fixture
  worktree writes a verified compact bundle/patch/untracked archive (excluding
  ignored build outputs) with a manifest `expires_at`, removes the worktree, and
  subsequent scanning classifies the salvage directory as `durable-reclaimable`
  once its TTL expires.
- **AC06:** In a live-machine validation run against the owner's untouched host
  clutter, `scan` + `plan --dry-run` accurately identifies the stale release runs,
  completed/missing worktrees, superseded `Athens-*` series and old salvage while
  marking live worktrees `live-protected` and `ccache`/`bpr-compiler-cache`
  `bounded-cache`, and an owner-approved `apply` frees durable space cleanly.
- **AC07:** `watch --check --json` triggers `alert: true` on fixture low-headroom,
  rapid-growth (> threshold) and stale-worktree-count conditions, respects the
  quiet window on immediate re-runs, and modifies no files inside watched roots.
- **AC08:** `watch --render-schedule launchd` outputs a valid, non-daemon
  interval plist referencing the installed skill script without writing to
  `~/Library/LaunchAgents/`.
- **AC09:** Executing an approved `archive-and-remove` action against a fixture
  cold-archive destination copies the target (excluding configured build patterns
  when `--strip-builds` is set), writes and verifies `manifest.json` checksums,
  removes the local copy only after verification, and records a searchable entry in
  `archive-index.jsonl` returned by `archived --search --json`.
- **AC10:** When the configured cold-archive destination is unmounted (e.g., fails
  the mountpoint check), unreachable, insufficient on space, or fails checksum
  verification, `apply` fails closed for that action and leaves the local source
  directory completely intact.
