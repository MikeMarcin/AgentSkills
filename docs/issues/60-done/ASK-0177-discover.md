---
schema: "implement-rfc.card.v1"
id: "ASK-0177"
title: "Explain the guidance selected for a path and task"
status: "Done"
rfcs: ["RFC-ASK-0030"]
depends_on: ["ASK-0176"]
metadata: {"criterion_coverage":["RFC-ASK-0030-AC02","RFC-ASK-0030-AC03"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0030-AC02","outcome":"pass","revision":"fee6b6cbae61cc39be3f6ca5d6de703ab6a3b955","evidence":{"kind":"observation","detail":"test_guidance.test_current compared task-specific sources in independent worktrees, working edits and HEAD. Reported both conflicting files, a lost source anchor, missing link and path escape. No document commands executed."}},{"criterion":"RFC-ASK-0030-AC03","outcome":"pass","revision":"fee6b6cbae61cc39be3f6ca5d6de703ab6a3b955","evidence":{"kind":"observation","detail":"test_guidance.test_current compared task-specific sources in independent worktrees, working edits and HEAD. Reported both conflicting files, a lost source anchor, missing link and path escape. No document commands executed."}}]
---

# Explain the guidance selected for a path and task

[Install AgentDocs in an unfamiliar repository](../../rfcs/RFC-ASK-0030-agentdocs.md#acceptance) · [guidance](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#guidance) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own deterministic discovery, provenance, ignored caches and focused validation. Preserve existing adapters' local link and budget checks.

**Required criteria** — RFC-ASK-0030-AC02, RFC-ASK-0030-AC03.

**Verify** — Switch worktrees, edit a scoped rule and change the task. Verify the selected sources and conflicts. Break a link and an anchor and put a harmless command in the document. Confirm no command ran.

**Back out** — Discard the generated index and fall back to direct path discovery. Keep the repository's own instructions readable.
