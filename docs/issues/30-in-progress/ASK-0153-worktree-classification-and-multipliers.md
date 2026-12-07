---
schema: "implement-rfc.card.v1"
id: "ASK-0153"
title: "Worktree inventory, semantic classifier, multipliers and SKILL.md"
status: "In Progress"
rfcs: ["RFC-ASK-0025"]
depends_on: ["ASK-0152"]
metadata: {"milestone_plan":{"id":"agentic-disk-hygiene","path":"docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json"},"imported_from":"DRAFT-0002"}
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
