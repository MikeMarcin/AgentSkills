---
schema: "implement-rfc.card.v1"
id: "ASK-0153"
title: "Worktree inventory, semantic classifier, multipliers and SKILL.md"
status: "Done"
rfcs: ["RFC-ASK-0025"]
depends_on: ["ASK-0152"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0002"}
acceptance: [{"criterion":"AC04","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"dh_worktrees.py enumerates every registered Git worktree regardless of byte size (using git --no-optional-locks) plus unregistered orphan directories under worktree_roots; verified in test_ac04_size_independent_worktrees_and_orphans."}},{"criterion":"AC05","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"dh_classify.py assigns durable-reclaimable, needs-triage (with archive_recommended when cold_archive configured), bounded-cache (with cap_advice, never durable-reclaimable), and live-protected; verified in test_ac05_semantic_classifier_series_salvage_archive_and_caches."}},{"criterion":"AC06","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"detect_structural_findings emits duplicated-worktree-cache and oversized-build-dir findings; verified with duplicated build/.cpm-cache across two sibling worktrees in test_ac06_structural_multiplier_duplicate_worktree_cache."}},{"criterion":"AC07-consumers","outcome":"pass","revision":"d7e451197cc88990920a246df5b1887a9a6fd0b6","evidence":{"kind":"command","detail":"disk_hygiene.py, SKILL.md, references/config-and-taxonomy.md, mask-source.json, README.md, and scripts/run_tests.py registered; symlinked two-consumer isolation and 0 privacy findings verified in test_ac07_snapshot_growth_deltas_and_two_symlinked_consumers."}}]
---

# Worktree inventory, semantic classifier, multipliers and `SKILL.md`

## Scope and acceptance

Implement [RFC-ASK-0025](../../rfcs/RFC-ASK-0025-disk-hygiene-inventory-and-diagnosis.md)
AC04, AC05, AC06 and the MASK multi-consumer resolution half of AC07 in
`skills/disk-hygiene/`:

- Size-independent Git worktree inventory (registered + `MISSING`/prunable + dirty/unmerged)
  and unregistered orphan directory discovery under configured worktree roots.
- Semantic classifier (`durable-reclaimable`, `needs-triage`, `bounded-cache`,
  `live-protected`), including versioned-series detection (`-vNNN`, `-RNN`),
  `archive_recommended` hints when `cold_archive` is configured, and cache cap
  advice.
- `structural_findings` detector for repeated per-worktree caches and oversized build dirs.
- `SKILL.md` read-only diagnosis workflow, README catalog entry, and symlinked
  two-consumer fixture checks.
