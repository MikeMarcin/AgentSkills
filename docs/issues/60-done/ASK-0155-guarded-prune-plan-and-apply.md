---
schema: "implement-rfc.card.v1"
id: "ASK-0155"
title: "Guarded prune plan/apply, worktree declutter and TTL salvage"
status: "Done"
rfcs: ["RFC-ASK-0026"]
depends_on: ["ASK-0153"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0004"}
acceptance: [{"criterion":"RFC-ASK-0026:AC01","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_prune.py -v","detail":"test_ac01_deterministic_plan_hash_apfs_set_math_and_approval_gate passed: verified deterministic SHA-256 plan_hash across runs, real macOS APFS cp -c set-level estimated_reclaim_bytes (0 + warning for 1 clone, single extent credited once when both clones planned), and fail-closed refusal (exit 2, zero mutations) on missing, mismatched, or tampered --approve-plan."}},{"criterion":"RFC-ASK-0026:AC02","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_prune.py -v","detail":"test_ac02_toctou_fail_closed_live_dirty_and_symlink_escape passed: verified immediate pre-action re-checks block targets that became live-protected (active process CWD), acquired dirty files (worktree_became_dirty), or were replaced by an escaping symlink (symlink_escape), leaving unsafe and external targets untouched while reporting structured blocking_preconditions."}},{"criterion":"RFC-ASK-0026:AC03","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_prune.py -v","detail":"test_ac03_hard_refusals_live_bounded_cache_and_dirty_unmerged passed: verified plan and apply hard-refuse live-protected and bounded-cache targets (including forged plans), refuse dirty/unmerged worktrees without explicit --salvage-worktrees or --allow-dirty per-item selection, and honor explicit --allow-dirty."}},{"criterion":"RFC-ASK-0026:AC04","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_prune.py -v","detail":"test_ac04_git_native_worktree_declutter_missing_tiny_and_orphan passed: verified Git-native worktree prune for MISSING entries, git worktree remove for tiny clean merged worktree + safe git branch -d, verified unregistered orphan dir removal, and preservation of locked/unselected worktrees."}},{"criterion":"RFC-ASK-0026:AC05","outcome":"pass","revision":"f82acfa198b30300da7412129637d9fc3990a420","evidence":{"kind":"command","command":"python3 -B -m unittest skills/disk-hygiene/tests/test_disk_hygiene_prune.py -v","detail":"test_ac05_compact_salvage_excludes_builds_and_reclassifies_after_ttl passed: verified salvage-and-remove-worktree creates verified commits.bundle, working-tree.patch, untracked.tar.gz (excluding ignored build/ outputs), and manifest.json with 14-day expires_at TTL before removing worktree, and verified scan reclassifies expired salvage as durable-reclaimable for reap-expired-salvage."}}]
---

# Guarded prune plan/apply, worktree declutter and TTL salvage

## Scope and acceptance

Implement [RFC-ASK-0026](../../rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md)
AC01–AC05 in `skills/disk-hygiene/`:

- Deterministic `plan --json` with `plan_hash`, set-level APFS clone-group
  reclaimable estimates, and explicit safety preconditions.
- `apply --plan PATH --approve-plan HASH --json` with immediate fail-closed
  precondition re-verification (live, dirty, symlink escape, containment) and hard
  refusals for `live-protected` and `bounded-cache`.
- Git-native worktree declutter (`git worktree prune`, `git worktree remove`,
  opt-in safe `git branch -d`) and orphan directory cleanup.
- `salvage-and-remove-worktree` producing verified compact bundle/patch/untracked
  archives with `manifest.json` TTL (`expires_at`) plus `reap-expired-salvage`.
- Update `skills/disk-hygiene/SKILL.md` with the preview/approval prune workflow
  and add fixture tests.
