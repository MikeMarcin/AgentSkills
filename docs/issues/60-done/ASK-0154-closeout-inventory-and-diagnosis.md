---
schema: "implement-rfc.card.v1"
id: "ASK-0154"
title: "Close out RFC-ASK-0025"
status: "Done"
rfcs: ["RFC-ASK-0025"]
depends_on: ["ASK-0152", "ASK-0153"]
closeout_for: ["RFC-ASK-0025"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0003"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac01_config_missing_init_and_readonly_scan passed: fail-closed missing/malformed config, init-config --dry-run/--write, DISK_HYGIENE_CONFIG, strictly read-only scan preserving watched roots and .git/index."}},{"criterion":"AC02","outcome":"pass","revision":"e70f4faeca67ee5c7303b5bae0af7f6023ffe92e","evidence":{"kind":"command","detail":"test_ac02_apfs_clone_aware_and_portable_fallback_sizing passed on macOS APFS cp -c 2 MiB clones and portable posix-blocks fallback."}},{"criterion":"AC03","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac03_liveness_protection_cwd_lock_grace_and_degraded passed with real live subprocess CWD, locked Git worktree, recent-activity grace window, and liveness_degraded warning."}},{"criterion":"AC04","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac04_size_independent_worktrees_and_orphans passed for all 5 registered worktrees (including tiny merged and missing prunable) plus unregistered orphan dir."}},{"criterion":"AC05","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac05_semantic_classifier_series_salvage_archive_and_caches passed across durable-reclaimable, needs-triage with archive_recommended, and bounded-cache cap advice."}},{"criterion":"AC06","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac06_structural_multiplier_duplicate_worktree_cache passed for duplicated build/.cpm-cache across two sibling worktrees."}},{"criterion":"AC07","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"test_ac07_snapshot_growth_deltas_and_two_symlinked_consumers passed for snapshot growth deltas, --since 24h, and two symlinked MASK consumer contexts."}}]
---

# Close out RFC-ASK-0025

RFC_BASE_SHA: 05d86be0f0feeeda97bc264b37f09748ad2d9208

Planned local cards: ASK-0152, ASK-0153, ASK-0154.

## Scope and acceptance

Close out [RFC-ASK-0025](../../rfcs/RFC-ASK-0025-disk-hygiene-inventory-and-diagnosis.md)
by verifying AC01–AC07 together through the symlinked skill surface and offline
fixture suite.

| Criterion | Check | Outcome | Implementation commit |
|---|---|---|---|
| AC01 | `test_ac01_config_missing_init_and_readonly_scan`: missing config fails closed (`config_missing`, exit 2, writes nothing); `init-config --dry-run`/`--write` work; `DISK_HYGIENE_CONFIG` and `--config` scan produces valid `disk-hygiene.scan.v1` JSON and `--text` without modifying any watched-root file or `.git/index` (`git --no-optional-locks`); malformed `project.json` and credentials in `cold_archive` fail closed. | Pass | `e70f4faeca67ee5c7303b5bae0af7f6023ffe92e`, `d7e451197cc88990920a246df5b1887a9a6fd0b6` |
| AC02 | `test_ac02_apfs_clone_aware_and_portable_fallback_sizing`: real macOS APFS `cp -c` 2 MiB clone across sibling dirs reports `sizing_mode: apfs-clone-aware`, `private_bytes = 0`, `reclaimable_bytes = 0`, `shared_clone_bytes >= 2 MiB` per dir and credits the single physical extent once when both clones are inside the same scanned target; portable fallback returns `posix-blocks`. | Pass | `e70f4faeca67ee5c7303b5bae0af7f6023ffe92e` |
| AC03 | `test_ac03_liveness_protection_cwd_lock_grace_and_degraded`: live subprocess holding CWD in a fixture worktree protects both the worktree and its `build/` dir (`active-process-cwd`), locked Git worktree carries `git-worktree-locked`, recent build dir carries `recent-activity-grace-window`, none appear in `durable-reclaimable`, and missing `lsof` sets `liveness_degraded: true` with a warning. | Pass | `e70f4faeca67ee5c7303b5bae0af7f6023ffe92e`, `d7e451197cc88990920a246df5b1887a9a6fd0b6` |
| AC04 | `test_ac04_size_independent_worktrees_and_orphans`: `worktrees --json` reports all 5 registered worktrees (main, tiny `MERGED, CLEAN`, `MISSING` prunable, unmerged `ahead=1`, dirty `1m/1u`) regardless of size plus the unregistered orphan directory under `worktree_roots`. | Pass | `d7e451197cc88990920a246df5b1887a9a6fd0b6` |
| AC05 | `test_ac05_semantic_classifier_series_salvage_archive_and_caches`: assigns `durable-reclaimable` to clean merged worktrees, idle build dirs, expired salvage manifests, superseded `-v001`/`-R7` series members and orphaned agent logs; assigns `needs-triage` to dirty worktrees, duplicate origin clones, active salvage and cold historical items (with `archive_recommended: true` when `cold_archive` is configured); assigns `bounded-cache` (never `durable-reclaimable`) with over-budget/uncapped `cap_advice`. | Pass | `d7e451197cc88990920a246df5b1887a9a6fd0b6` |
| AC06 | `test_ac06_structural_multiplier_duplicate_worktree_cache`: per-project `build/.cpm-cache` duplicated across 2 sibling worktrees emits `structural_findings` entry (`duplicated-worktree-cache`, `worktree_count: 2`, `wasted_bytes >= 131072`). | Pass | `d7e451197cc88990920a246df5b1887a9a6fd0b6` |
| AC07 | `test_ac07_snapshot_growth_deltas_and_two_symlinked_consumers`: two `scan --save-snapshot` runs across a 512 KiB growth event compute accurate positive `root_deltas` and `category_deltas` (and `--since 24h`); two distinct consumer temp dirs resolving `skills/disk-hygiene` through symlinks stay completely isolated with zero writes into the skill package. | Pass | `e70f4faeca67ee5c7303b5bae0af7f6023ffe92e`, `d7e451197cc88990920a246df5b1887a9a6fd0b6` |

## Verification and execution record

- `python3 -B -m unittest discover -s skills/disk-hygiene/tests -p 'test_*.py' -v`: PASS (`Ran 7 tests in 22.069s OK`, macOS Darwin APFS).
- `python3 -B scripts/verify_documentation.py --root .`: PASS (`26 RFCs, 158 cards; 0 structural violations`).
- `python3 -B skills/implement-rfc/scripts/validate_portable_agents.py --source-only`: PASS (`portable source valid`).
- `python3 -B skills/implement-rfc/scripts/issue_board.py --repo-root . validate --json`: PASS (`valid: true`, `158` cards, `0` errors).
- Privacy check over `skills/disk-hygiene/`: PASS (`0` consumer-name or native-path findings).
- All tests executed strictly in disposable `tempfile.TemporaryDirectory()` fixtures; host disk clutter and unrelated `skills/clang-split-refactor/` edits untouched.

Closeout review runtime: implementing agent self-review (fixed `git --no-optional-locks` read-only `.git/index` preservation, fixed `ATTR_CMNEXT_CLONE_REFCNT = 0x00001000` verified against Darwin SDK, fixed ancestor/descendant CWD liveness scoping to avoid `/` and `$HOME` false positives, and removed dead local variable in `dh_classify.py`).

Next eligible milestone: `guarded-pruning-and-declutter` (`RFC-ASK-0026`, starting with `ASK-0155`).
