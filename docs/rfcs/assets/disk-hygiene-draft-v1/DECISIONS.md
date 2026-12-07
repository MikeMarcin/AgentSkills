# Design record

## Scope and provenance

Agentic disk hygiene pack, draft revision 1, authored 2026-12-07 from a read-only
host disk audit and design conversation with the owner. No earlier originals.
Existing host disk clutter was deliberately left untouched so it can serve as the
live validation pass once the skill is implemented.

## Pack terminology

- **Durable reclaimable** (`durable-reclaimable`): dead or superseded disk usage
  whose removal frees space without immediate refill churn (for example, clean
  merged worktrees, idle build directories in merged trees, expired **salvage
  bundles**, and non-latest members of a versioned asset/build series). Avoid
  calling this "cache".
- **Bounded cache** (`bounded-cache`): a shared compiler or package cache (such as
  `ccache`, `bpr-compiler-cache`, or package-manager stores) whose deletion causes
  immediate rebuild/redownload churn. Managed by size caps, never by normal prune
  deletion.
- **Live protected** (`live-protected`): any worktree or directory currently tied
  to a running process CWD, a Git worktree lock, the recent-activity grace window,
  or a user-pinned glob. Hard-excluded from deletion.
- **Needs triage** (`needs-triage`): stale or duplicated storage requiring an
  explicit human choice before removal (dirty or unmerged worktrees, duplicate
  clones of the same remote, unclassified large staging directories).
- **Private bytes** (`private_bytes`): physical bytes uniquely owned by a target
  and not shared via APFS copy-on-write clones or external hardlinks. Distinct from
  `logical_bytes` (which double-counts clones) and `reclaimable_bytes` (which adds
  clone groups whose entire reference count falls inside the target or deletion set).
- **Salvage bundle**: a compact, source-only archive (`manifest.json`,
  `commits.bundle`, `working-tree.patch`, `untracked.tar.gz`) excluding build/cache
  outputs and stamped with an explicit `expires_at` TTL so dirty worktrees can be
  safely retired without creating permanent multi-GB preservation graveyards.
- **Structural multiplier**: a repeated per-worktree dependency cache or oversized
  build pattern (such as `build/.cpm-cache` duplicated across sibling worktrees)
  surfaced as an upstream configuration fix rather than a symptom to delete.
- **Cold archive** (`cold_archive` / `archive-and-remove`): an optional off-device
  destination (such as the owner's NAS) configured in personal config for
  fail-closed copy→verify→delete offloading of historical artifacts, art/build
  iterations, transcripts, or **salvage bundles** that should not be permanently
  destroyed yet do not need to occupy local SSD capacity.

## Decisions

| Decision | Requirement/acceptance | Status and actual answer | Rationale/consequences | Depends on / affected artifacts |
|---|---|---|---|---|
| S1 Live-clutter validation | RFC-DRAFT-0002 AC06 | **Settled:** "Don't do the obvious cleanup pass we can use that as a test that the skills works." | Keep existing 2026-12-07 host clutter untouched until `disk-hygiene` is ready to run against it; automated tests still use disposable fixtures only. | RFC-DRAFT-0002, DRAFT-0006 |
| S2 Size-independent worktree declutter | RFC-DRAFT-0001 AC04; RFC-DRAFT-0002 AC04 | **Settled:** "Separately even worktrees that dont take up much actual disk space I would like to declutter if they've served their purpose." | Worktree listing and declutter cover every registered worktree (including 0-byte/tiny ones) plus unregistered orphan dirs, never filtered out by a byte threshold. | RFC-DRAFT-0001, RFC-DRAFT-0002, DRAFT-0002, DRAFT-0004 |
| S3 APFS clone-aware sizing | RFC-DRAFT-0001 AC02; RFC-DRAFT-0002 AC01 | **Settled:** "Part of the issue with grand perspective is that it cant understand what is shared on APFS, it ends up showing giant chunks of chrome apps which are all really the same bytes on disk." | Use macOS `getattrlist` (`ATTR_CMNEXT_PRIVATESIZE`, `CLONEID`, `CLONE_REFCNT`) via Python stdlib `ctypes` so shared clone extents are not misreported as reclaimable space. | RFC-DRAFT-0001, RFC-DRAFT-0002, DRAFT-0001, DRAFT-0004 |
| S4 Share immutable packages, isolate tests/builds | RFC-DRAFT-0001 AC06; RFC-DRAFT-0003 AC01–AC04 | **Settled:** "Yeah I don't think the tests can be easily shared but the packages certainly can. And I agree that's a nice disk-hygiene pattern." | `disk-hygiene` detects repeated per-worktree caches as structural multipliers; `BetterPullReview` shares `CPM_SOURCE_CACHE` while keeping `build/<preset>/` isolated. | RFC-DRAFT-0001, RFC-DRAFT-0003, DRAFT-0002, DRAFT-0007 |
| S5 Cold-archive (NAS) offload tier | RFC-DRAFT-0001 AC05; RFC-DRAFT-0002 AC09–AC10 | **Settled:** "I also don't know if you considered archiving to the NAS for things that we can't safely delete but don't need here." / "Yes" (to folding cold-archive offload into the pack). | Provides a fail-closed copy→verify→delete middle tier for ~80–100 GiB of cold historical artifacts (`~/Documents/Codex`, `~/Downloads/Athens-*`, transcripts, old salvage) without hardcoding NAS details in the portable skill. | RFC-DRAFT-0001, RFC-DRAFT-0002, DRAFT-0002, DRAFT-0009, DRAFT-0006 |
| D1 Deletion mechanism (permanent remove vs OS Trash) | RFC-DRAFT-0002 Two-phase plan/apply, AC04 | **Settled:** "Permanent removal after plan_hash approval (frees SSD space immediately; use NAS archive or salvage for anything worth keeping)." | Moving 60 GiB build dirs to macOS Trash does not free disk headroom until Trash is emptied; safety comes from `plan_hash`, live precondition re-checks, NAS cold archive, and optional compact salvage for dirty trees. | RFC-DRAFT-0002, DRAFT-0004 |
| D2 Platform scope for v1 | RFC-DRAFT-0001 APFS sizing & liveness, AC02–AC03 | **Settled:** "macOS-native APFS/lsof/launchd fidelity + portable stdlib fallbacks on Linux/Windows (defer native Windows qualification)." | Matches the owner's primary host and avoids blocking v1 closeout on unavailable native Windows qualification lanes. | RFC-DRAFT-0001, DRAFT-0001, DRAFT-0003 |
| D3 Watch scheduling surface (no-daemon boundary) | RFC-DRAFT-0002 Watch, AC07–AC08 | **Settled:** "Stateless `watch --check --json` + opt-in `watch --render-schedule <launchd\|cron\|prompt>` templates (never auto-writing LaunchAgents)." | Honors `AgentSkills`'s no-daemon rule while giving an easy one-step `launchd` or `/schedule` hook for unattended alerts. | RFC-DRAFT-0002, DRAFT-0005 |
| D4 Dirty/unmerged worktree salvage vs hard refuse | RFC-DRAFT-0002 Salvage TTL, AC05 | **Settled:** "Offer opt-in compact source-only salvage bundle (git bundle + diff + untracked, excluding builds) with 14-day local TTL or NAS offload." | Directly eliminates the observed 10.9 GiB of permanent `retired-worktree-evidence` / `worktree-cleanup-preserved-*` graveyards while preserving recoverability. | RFC-DRAFT-0002, DRAFT-0004, DRAFT-0009 |
| D5 Cross-repo `BetterPullReview` CPM cache import and sandbox policy | RFC-DRAFT-0003 AC01–AC04 | **Settled:** "Implement both but 0003 needs to become a proper BetterPullReview RFC through its issue tracker." | Import RFC-DRAFT-0001 and RFC-DRAFT-0002 into `AgentSkills`; import and implement RFC-DRAFT-0003 separately inside `BetterPullReview` through its own RFC/issue tracker. | RFC-DRAFT-0003, DRAFT-0007, DRAFT-0008 |
| D6 Cold-archive transport backend and build-stripping default | RFC-DRAFT-0002 Cold-archive offload, AC09–AC10 | **Settled (delegated):** "You decided the best transport to Jaeger-NAS." Selected: `rsync` over SSH/Tailscale as primary NAS backend, plus mounted-path backend (with mountpoint check) for external volumes/fixtures; `--strip-builds` default on for checkout/release-run trees, off for art/log bundles. Hostname/path stays in personal config, never hardcoded in the skill. | Avoids macOS SMB sleep/mount drops and slow small-file overhead; provides resumable transfers, native `--exclude` stripping, and end-to-end verification using existing SSH/Tailscale auth. | RFC-DRAFT-0002, DRAFT-0009 |

## Open frontier and explicit deferrals

- **Material open questions:** None. All material decisions (S1–S5, D1–D6) are
  settled by the owner on 2026-12-07.
- **Explicit deferrals:**
  - Background daemon or continuous filesystem watcher (`FSEvents`) — ruled out by
    `AgentSkills` policy.
  - Automatic cross-worktree sharing of compiled C++ object/test binaries (`build/dev/tests/`)
    — explicitly rejected by owner to preserve isolation.
  - Automatic deletion or shrinking of macOS OS-update APFS snapshots (`tmutil`) or
    Xcode Simulator runtimes — surfaced in headroom context only.
  - Skill ID naming (`disk-hygiene`) and numeric defaults (`60m` recent-activity
    grace window, `7d` idle build threshold, `14d` salvage TTL, `256 MiB` duplicate
    cache multiplier threshold, `10 GiB` build-size warning, `100 GiB` / `15%` free
    floor, `25 GiB / 24h` growth alert, `5` stale worktrees, `6h` alert quiet window,
    `4h` `launchd` interval) are proposals subject to revision.

## Checks and confirmation

- **Structural validity:** validated with
  `python3 skills/implement-rfc/examples/milestone-plans/validate.py docs/rfcs/assets/disk-hygiene-draft-v1/milestone-plan.json`
  (reported `Structurally valid; references and semantic coverage unchecked.`).
  `MILESTONES.md` was generated directly via `--render`. Repository documentation
  check `python3 -B scripts/verify_documentation.py --root .` passed with 0
  structural violations.
- **Design readiness:** All four milestones (`inventory-and-diagnosis`,
  `guarded-pruning-and-declutter`, `periodic-watch-and-alerts`, and
  `bpr-shared-cpm-cache`) are design-ready with S1–S5 and D1–D6 settled.
- **Confirmation:** Owner authorized `/implement-rfc` execution and explicitly
  answered D1–D5 on 2026-12-07 (after settling S1–S5 and D6).
- **Execution eligibility:** Evaluated at live import by `implement-rfc`
  separately in `AgentSkills` (RFC-DRAFT-0001 and RFC-DRAFT-0002) and
  `BetterPullReview` (RFC-DRAFT-0003).

## Continuation

Proceed with authorized `implement-rfc` import and milestone execution in
`AgentSkills` (Milestones 1–3), followed by `BetterPullReview` import and execution
(Milestone 4). Keep host clutter untouched until owner-attended live validation.
