---
schema: "implement-rfc.card.v1"
id: "ASK-0202"
title: "Isolate the two portable skill packages"
status: "Done"
rfcs: ["RFC-ASK-0035"]
depends_on: []
metadata: {"primary":["AC01"],"milestone_plan":{"id":"agentskills-refine-animation-v1","path":"docs/rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0035-AC01","outcome":"pass","revision":"c20c7df6ac6bbbe6dfaf0c06c9e82df29b574909","evidence":{"kind":"observation","detail":"Both quick_validate.py checks and skill_evals.py check passed. verify_selected_skill_imports.py validated the committed catalog entries using MASK, installed links in two disposable roots and exercised both modules from an unrelated directory. Alternating consumers retained their package, scratch and profile digests. Missing profiles refused locally. No host loading claim."}}]
---

# Isolate the two portable skill packages

## Scope and acceptance

[RFC-ASK-0035](../../rfcs/RFC-ASK-0035-portable-motion.md#acceptance) · AC01 · [Working detail](../../rfcs/assets/agentskills-refine-animation-v1/design/WORKSHEETS.md) · [Plan](../../rfcs/plans/agentskills-refine-animation-v1/milestone-plan.json)

Own the canonical package boundaries, catalog entries and explicit profile resolution in AgentSkills. Keep helpers local to the owning skill. Leave the manager and consumer repositories untouched.

## Verification

Validate each package using the current MASK package check. Run each through a linked consumer from a different working directory. Switch between two roots and verify profile isolation. Remove the selected profile and require an explicit local context or a safe refusal.

## Evidence to return

Record package discovery, matched frontmatter, relative asset resolution and the missing-context outcome.
