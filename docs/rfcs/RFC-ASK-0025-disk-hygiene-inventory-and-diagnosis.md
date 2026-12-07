---
id: "RFC-ASK-0025"
title: "Semantic disk-hygiene inventory, APFS-aware sizing and diagnosis"
status: "Implementing"
---

# Semantic disk-hygiene inventory, APFS-aware sizing and diagnosis

Part of the [agentic disk hygiene pack](assets/disk-hygiene-draft-v1/README.md)
(imported via [LIVE_IMPORT](assets/disk-hygiene-draft-v1.LIVE_IMPORT.md)). Pruning,
worktree decluttering and periodic watch build on this inventory in
[RFC-ASK-0026](RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md).
The companion `BetterPullReview` package-cache proposal (`RFC-DRAFT-0003`) is
tracked separately in `BetterPullReview` per settled decision D5.
Cards: [ASK-0152](../issues/30-in-progress/ASK-0152-scanner-apfs-and-liveness.md),
[ASK-0153](../issues/10-backlog/ASK-0153-worktree-classification-and-multipliers.md),
closeout [ASK-0154](../issues/10-backlog/ASK-0154-closeout-inventory-and-diagnosis.md).
Canonical live plan: [milestone-plan.json](plans/agentic-disk-hygiene/milestone-plan.json).
Decisions and terminology: [design record](assets/disk-hygiene-draft-v1/DECISIONS.md).

## Problem and grounded current behavior

Agentic development regularly drives the owner's 926 GiB macOS APFS Data volume
from ~200 GiB free down below 20 GiB overnight. Ad-hoc cleanup prompts to agents and
generic disk treemaps (GrandPerspective, WinDirStat) fail to stop this pressure for
five observed reasons captured during the 2026-12-07 read-only audit on this host
(788 GiB used / 86 GiB free):

1. **Size is conflated with durable reclaimability.** Blind `du` passes target hot
   shared compiler caches (`~/Library/Caches/bpr-compiler-cache` at 18.6 GiB,
   `~/Library/Caches/ccache` at 7.5 GiB capped at 20 GB with a 48% hit rate,
   `~/Library/Caches/aito` at 3.0 GiB), producing a temporary jump in free space
   that refills immediately while making subsequent builds slower.
2. **Agentic sprawl spans many roots outside any single repository.** Observed
   space sits across `~/.codex/release-runs/` (84.0 GiB, including 81.3 GiB in
   `v0.5.5-20261201`), `BetterPullReview/.claude/worktrees/` (69.7 GiB across 9
   active locked worktrees, growing +2.5 GiB in 3 minutes), `~/Documents/Codex/`
   (37.0 GiB), `~/bpr-*` and `~/.attended-review-state` (~21.7 GiB),
   `~/Downloads/Athens-*` (21.4 GiB across 81 folders, including versioned series
   such as `Athens-Mine-Production-R7`, `R8`, `R16`, `R17`), `~/.codex/sessions/`
   and `~/.claude/projects/` (22.4 GiB), `~/.codex/worktrees/` (13.2 GiB),
   previous cleanup-preservation directories (`~/.codex/retired-worktree-evidence`
   8.8 GiB, `~/Documents/worktree-cleanup-preserved-20261115/16` 1.1 GiB,
   `BetterPullReview.superseded-worktrees` 0.9 GiB), `~/.mask/` (~9.3 GiB with
   repo `.mask/sessions`), and `/private/tmp/claude-501` (2.6 GiB).
3. **Worktrees leak both disk space and workspace clutter.** The audit found 39
   registered Git worktrees across `~/Documents/GitHub` (8 `MISSING` prunable
   entries, 7 `MERGED, CLEAN` idle entries, 9 live locked `BetterPullReview`
   worktrees, and 9 unmerged/dirty worktrees spread into `~/.codex/worktrees`,
   `~/Downloads/Athens-*`, and `/private/tmp/claude-501`) plus ~20+ unregistered
   orphan directories under `~/.codex/worktrees/`. Even small or empty completed
   worktrees need to be surfaced for decluttering.
4. **APFS copy-on-write clones distort logical disk totals.** Tools that sum
   logical `st_blocks` double-count APFS clonefiles (e.g., Chrome Apps, `pnpm`
   store links such as `PlaceOfMind/node_modules/.pnpm`). Verified on this host via
   Python stdlib `ctypes` calling macOS `getattrlist(2)` with `ATTR_FILE_ALLOCSIZE`,
   `ATTR_CMNEXT_PRIVATESIZE`, `ATTR_CMNEXT_CLONEID` and `ATTR_CMNEXT_CLONE_REFCNT`:
   after `cp -c`, both 1 MiB clones report `alloc=1048576`, `priv=0`, identical
   `clone_id`, and `refcnt=2`.
5. **Static snapshots hide overnight leaks and structural multipliers.** Without a
   prior baseline, a scan cannot show what grew by 150+ GiB in 24 hours, nor flag
   repeated per-worktree dependency caches (e.g., 1.88 GiB `build/.cpm-cache`
   duplicated in every `BetterPullReview` worktree alongside 37.4 GiB `build/dev/tests/`).

`AgentSkills` currently has no skill for diagnosing or managing agentic disk usage
([README.md](../../README.md)). Per repository rules, portable skill payloads
and deterministic helper scripts belong under `skills/<id>/`, while machine-specific
and project-specific paths stay outside the skill in user/consumer config.

## Proposed behavior and boundaries

### Skill packaging and configuration separation

Add a portable skill package `skills/disk-hygiene/` with `SKILL.md`, references,
deterministic stdlib Python 3.11+ scripts, and offline fixture tests registered in
`scripts/run_tests.py`.

Machine paths and project rules never live inside the skill package:

- **Personal machine config** (default `~/.config/disk-hygiene/config.json`,
  overridable via `--config PATH` or `DISK_HYGIENE_CONFIG`): declares watched
  repository roots, agent state/worktree roots, staging/download globs, bounded
  cache rules (path + optional budget/tool), salvage archive root + TTL (default
  14 days), optional `cold_archive` destination (mounted share path or SSH/tailnet
  `rsync` URI, reusing existing OS/SSH auth with zero embedded credentials),
  protected/pinned globs, and local snapshot-store path (default
  `~/.local/state/disk-hygiene/snapshots/`). Missing config produces a clear
  machine-readable onboarding error and a starter template generator (`init-config
  --dry-run` / `--write`) rather than silently scanning arbitrary host directories.
- **Optional per-project config** (`<repo>/.mask/skill-config/disk-hygiene/project.json`):
  declares project-specific build directory globs, shareable-package-cache patterns
  (e.g. `build/.cpm-cache`), and superseded asset/artifact version-series patterns.
  Invalid or malformed config fails closed with a structured JSON error.

### APFS clone-aware and portable sizing

Every scanned directory or candidate reports three byte metrics:

- `logical_bytes`: traditional allocated size (hardlink-deduplicated by `(st_dev, st_ino)`).
- `private_bytes`: bytes uniquely owned by entries inside that target — on macOS APFS,
  computed via `getattrlist(2)` / `getattrlistbulk(2)` using `ATTR_CMNEXT_PRIVATESIZE`,
  `ATTR_CMNEXT_CLONEID`, and `ATTR_CMNEXT_CLONE_REFCNT`. When every clone of a
  `clone_id` (`count == refcnt`) resides inside the same target directory or planned
  deletion set, one copy of its `alloc_bytes` is credited to `reclaimable_bytes`;
  when external clones exist (`count < refcnt`), those shared bytes are reported as
  `shared_clone_bytes` instead of reclaimable space.
- `reclaimable_bytes`: estimated bytes actually freed if that target is removed on
  its own (and recomputed across a multi-item set during planning in RFC-ASK-0026).

On non-APFS filesystems (Linux, Windows, non-APFS volumes), `private_bytes` and
`reclaimable_bytes` fall back cleanly to hardlink-deduplicated `st_blocks` (or file
size when `st_blocks` is unavailable), and the output marks `sizing_mode` as
`apfs-clone-aware` vs `posix-blocks` / `logical-fallback`.

### Liveness protection

Before classifying any candidate as reclaimable, the scanner collects active liveness
signals:

- **Active process CWDs and open working directories** (via `lsof` on macOS/Linux
  when available; structured warning if unavailable, never silently downgrading a
  configured live check without recording `liveness_degraded: true`).
- **Git worktree locks** (`locked` attribute from `git worktree list --porcelain`).
- **Recent-activity grace window** (default: 60 minutes mtime on build/staging
  entries, configurable).

Any worktree, directory or ancestor/descendant tied to a live process CWD or active
worktree lock is tagged `live-protected` with the blocking reason(s) and excluded
from reclaimable recommendations.

### Size-independent worktree and orphan inventory

For every Git repository discovered under configured repo roots (deduplicated by
resolved `--git-common-dir`), the scanner enumerates:

1. **All registered worktrees** regardless of disk size (including 0-byte or tiny
   worktrees): path, repo, branch or detached HEAD, `missing`/`prunable` state,
   `locked` state, `merged_into_default` (ancestor of default branch or `origin`
   HEAD), dirty counts (`modified`, `untracked`), ahead/behind vs default branch,
   last commit date, `live-protected` flags, and logical/private/reclaimable bytes
   (including ignored build subdirectories).
2. **Unregistered orphan directories** inside configured worktree roots (e.g.,
   `~/.codex/worktrees/*`, `<repo>/.claude/worktrees/*`) whose path is not present
   in any repo's `git worktree list` and is not `live-protected`.

### Semantic classification taxonomy

Every classified item receives exactly one primary class plus machine-readable
reason codes:

- `durable-reclaimable`: `MISSING`/prunable worktree entries; idle `MERGED, CLEAN`
  worktrees (of any size); ignored build directories inside idle/merged checkouts
  older than the configured idle threshold (default 7 days); non-latest members of
  configured or detected versioned series (e.g. `-v001`/`-v002`, `-R7`/`-R8`/`-R16`)
  when a newer revision exists and the older member is unpinned and idle; salvage
  archives past their TTL; and agent project-log directories whose corresponding
  worktree path no longer exists.
- `needs-triage`: idle unmerged or dirty worktrees; duplicate clones of the same
  Git origin URL across roots; unclassified large staging directories outside
  known repo/cache roots; historical agent logs/iteration dumps that should not be
  permanently deleted blindly; and active-age salvage archives before TTL expiry.
  When a `cold_archive` target is configured, idle historical/staging items and
  salvage archives additionally carry `archive_recommended: true` to distinguish
  "offload to cold archive" from "delete permanently".
- `bounded-cache`: configured or recognized shared compiler/package caches (e.g.,
  `ccache`, `sccache`, `bpr-compiler-cache`, Cargo/uv/pip/pnpm/Homebrew caches).
  Never classified as `durable-reclaimable`; reports current size, configured or
  tool-reported cap when available, and cap-configuration advice when over budget
  or uncapped.
- `live-protected`: active checkouts, running-process CWDs, locked worktrees,
  recent-activity entries, and user-pinned globs.

### Structural multiplier diagnostics

The scanner inspects repeated patterns across sibling worktrees of the same
repository (and configured per-project shareable-cache globs) and emits a dedicated
`structural_findings` section whenever the same cache or dependency directory
appears in 2+ worktrees above a threshold (default 256 MiB total duplicated bytes,
e.g., `build/.cpm-cache` or `.venv`), or when per-worktree build artifacts exceed a
configured size warning (default 10 GiB). Findings explain the multiplier rather than
suggesting cache deletion.

### Snapshot persistence, growth deltas and host headroom

Each `scan` command is read-only with respect to user workspaces; when `--save-snapshot`
is passed (default on for `scan` unless `--no-snapshot` is set), it writes one
compact JSON summary (volume headroom, APFS local snapshot count via `tmutil
listlocalsnapshots` on macOS, per-root and per-category byte totals, worktree
counts) to the configured snapshot directory.

When a prior snapshot exists, `scan` computes `deltas` against the most recent
snapshot and the closest ~24h / ~7d snapshots (when available), surfacing top
growing roots and categories alongside top `durable-reclaimable` items.

### CLI and skill surface

Provide a single stdlib CLI entrypoint `skills/disk-hygiene/scripts/disk_hygiene.py`
with subcommands `init-config`, `scan` (`--json`, `--text`, `--no-snapshot`,
`--since DURATION`), and `worktrees` (`--json`, `--text`, `--include-small`,
defaulting to showing all worktrees regardless of size). `SKILL.md` instructs agents
to run the deterministic scanner first, present headroom + growth deltas +
worktree declutter table + durable reclaimables + structural findings, and never
recommend wiping `bounded-cache` items or touching `live-protected` items.

### Settled design decisions

- **Platform scope (D2 — settled):** v1 delivers macOS-native APFS/`lsof`/`launchd`
  fidelity with portable stdlib fallbacks on Linux and Windows; native Windows
  handle/reparse-point and Task Scheduler qualification are deferred
  ([DECISIONS.md](assets/disk-hygiene-draft-v1/DECISIONS.md)).

## Acceptance

- **AC01:** Running `scan --json` against a disposable fixture root with a personal
  config and an optional per-project config produces a schema-valid JSON report
  without modifying any file inside the watched roots; running without a configured
  file fails closed with a structured onboarding error and writes nothing.
- **AC02:** On macOS APFS, cloning a multi-megabyte fixture file (`cp -c`) into two
  sibling directories reports `logical_bytes` reflecting both copies while reporting
  `private_bytes = 0` and `reclaimable_bytes = 0` for each directory individually,
  and credits the single physical extent once when both clones are inside the same
  scanned target.
- **AC03:** A fixture worktree or directory held as the CWD of a live subprocess,
  or marked `locked` in Git, is classified `live-protected` with explicit reason
  codes and never appears under `durable-reclaimable`.
- **AC04:** The worktree inventory reports every registered worktree (including a
  0-byte/tiny `MERGED, CLEAN` worktree, a `MISSING` prunable entry, an unmerged
  worktree, and a dirty worktree) with accurate Git state, plus an unregistered
  orphan directory placed inside a configured worktree root.
- **AC05:** The semantic classifier assigns `durable-reclaimable` to clean merged
  worktrees, idle build dirs in merged trees, expired salvage manifests and older
  members of a versioned series (`-v001`/`-v002`, `-R7`/`-R8`), assigns
  `needs-triage` to dirty/unmerged worktrees and duplicate clones (with
  `archive_recommended: true` on eligible cold historical items when
  `cold_archive` is configured), and assigns `bounded-cache` (never
  `durable-reclaimable`) to configured compiler/package caches with
  over-budget/uncapped cap advice.
- **AC06:** When two sibling fixture worktrees duplicate a configured shareable
  cache directory (such as `build/.cpm-cache`) above threshold, `scan --json`
  emits a `structural_findings` entry naming the duplicated pattern, count and
  total wasted bytes.
- **AC07:** Running `scan --save-snapshot` twice across a fixture growth event
  computes accurate positive byte deltas for the grown root and category in the
  second report, and the skill resolves cleanly via symlinked MASK deployment from
  two distinct consumer contexts without leaking consumer paths into the skill.
