---
schema: "implement-rfc.card.v1"
id: "ASK-0146"
title: "Add Gemini and Antigravity support across AgentSkills"
status: "Done"
rfcs: ["RFC-ASK-0022"]
depends_on: []
external_depends_on: ["ManageAgentSkills:MASK-0157"]
closeout_for: ["RFC-ASK-0022"]
acceptance: [{"criterion":"RFC-ASK-0022-AC01","outcome":"pass","revision":"faee2709001f07f89e9431aee95a746c7b7b9db7","evidence":{"kind":"command","detail":"validate_portable_agents.py --source-only returned portable source valid; test_render_runtime_adapters.py (25/25 OK), test_mask_workflow.py (13/13 OK), test_role_migration.py (13/13 OK), and MASK_TEST_PROGRAM=../ManageAgentSkills/mask.py test_strategy_mask_public.py (1/1 OK) passed, confirming .gemini/agents/rfc-*.md rendering, project/user mask-workflow.json roles, and real MASK deployment with .agents/skills.json and .agents/agents.json."}},{"criterion":"RFC-ASK-0022-AC02","outcome":"pass","revision":"faee2709001f07f89e9431aee95a746c7b7b9db7","evidence":{"kind":"command","detail":"Updated manage-agent-skills, attended-review, instamat-image-to-pbr, code-simplifier, writing-for-agents, concept-art-approval-pipeline, trellis-image-to-3d, and wizard per writing-for-agents without claiming unverified live host qualification; unit tests passed across concept-art-approval-pipeline (7/7 OK), wizard (11/11 OK), and attended-review (67 passed, 12 skipped needing external Hub, 0 failures)."}},{"criterion":"RFC-ASK-0022-AC03","outcome":"pass","revision":"faee2709001f07f89e9431aee95a746c7b7b9db7","evidence":{"kind":"command","detail":"scripts/verify_rfc_bundle.py --mask-program ../ManageAgentSkills and scripts/verify_mask_examples.py --mask-program ../ManageAgentSkills (2/2 OK) passed against committed HEAD and ManageAgentSkills (RFC-MASK-0028 / MASK-0157 commits 24c5825, 88b5bd9, d9797a9); scripts/verify_documentation.py --root . reported 0 structural violations. Pre-existing unrelated test_execution_strategy.py::test_attended_review_is_a_watched_fresh_context_boundary failure predates this work; live host loading and remote-station remain deferred/not_verified."}}]
---

# ASK-0146: Add Gemini and Antigravity support across AgentSkills

[RFC-ASK-0022](../../rfcs/RFC-ASK-0022-gemini-support.md) owns RFC-ASK-0022-AC01 through RFC-ASK-0022-AC03.
RFC_BASE_SHA: 5bf38528eee751abe7fd5b554674dd0f48330a66
Planned local card: ASK-0146.
External dependency: `ManageAgentSkills:MASK-0157` (`RFC-MASK-0028`, implemented in `24c5825afab2ead2f2dcb893fde3675d28517f3d` and `88b5bd95d26e824ecbf8be1c7d872c50abb305e2`, closed in `d9797a9c5040e9a44655be0fcb79946652401054`).

## Verification and execution record

| Criterion | Public check | Outcome | Implementation commit |
|---|---|---|---|
| RFC-ASK-0022-AC01 | `validate_portable_agents.py --source-only`, `test_render_runtime_adapters.py` (25/25), `test_mask_workflow.py` (13/13), `test_role_migration.py` (13/13), `test_strategy_mask_public.py` (1/1) | Pass | `faee2709001f07f89e9431aee95a746c7b7b9db7` |
| RFC-ASK-0022-AC02 | `concept-art-approval-pipeline` (7/7), `wizard` (11/11), `attended-review` (67 passed, 12 skipped, 0 failed); `writing-for-agents` prose check | Pass | `faee2709001f07f89e9431aee95a746c7b7b9db7` |
| RFC-ASK-0022-AC03 | `scripts/verify_rfc_bundle.py --mask-program ../ManageAgentSkills`, `scripts/verify_mask_examples.py --mask-program ../ManageAgentSkills` (2/2), `scripts/verify_documentation.py --root .` (`0 structural violations`); live host loading remains `not_verified` | Pass | `faee2709001f07f89e9431aee95a746c7b7b9db7` |
