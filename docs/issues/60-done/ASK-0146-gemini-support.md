---
schema: "implement-rfc.card.v1"
id: "ASK-0146"
title: "Add Gemini and Antigravity support across AgentSkills"
status: "Done"
rfcs: ["RFC-ASK-0022"]
depends_on: []
external_depends_on: ["ManageAgentSkills:MASK-0157"]
closeout_for: ["RFC-ASK-0022"]
acceptance: [{"criterion":"RFC-ASK-0022-AC01","outcome":"pass","revision":"daba207ecdb32c017efd2cf5d4d7a925bfe5f78c","evidence":{"kind":"command","detail":"Baseline 302cf3d failed Gemini CLI localAgentSchema.strict() (rejected mainAgent, permissionMode, subagent) and isValidToolName() (rejected edit_file, invoke_subagent, manage_subagents, run_command, send_message). Fixed in daba207 (paired with ManageAgentSkills 6569af1): render_runtime_adapters.py and prepare_mask_roles.py emit separate strict Gemini CLI roles (.gemini/agents/rfc-*.md) and Antigravity custom agents (.agents/agents/rfc-*.md project / ~/.gemini/config/agents/rfc-*.md user) with host-specific fields and tool allowlists. validate_portable_agents.py --source-only returned portable source valid; test_render_runtime_adapters.py + test_mask_workflow.py + test_role_migration.py (51/51 OK) passed on macOS."}},{"criterion":"RFC-ASK-0022-AC02","outcome":"pass","revision":"faee2709001f07f89e9431aee95a746c7b7b9db7","evidence":{"kind":"command","detail":"Updated manage-agent-skills, attended-review, instamat-image-to-pbr, code-simplifier, writing-for-agents, concept-art-approval-pipeline, trellis-image-to-3d, and wizard per writing-for-agents without claiming unverified live host qualification; unit tests passed on macOS across concept-art-approval-pipeline (7/7 OK), wizard (11/11 OK), and attended-review (67 passed, 12 skipped needing external Hub, 0 failures)."}},{"criterion":"RFC-ASK-0022-AC03","outcome":"pass","revision":"daba207ecdb32c017efd2cf5d4d7a925bfe5f78c","evidence":{"kind":"command","detail":"Verified on macOS against paired committed HEADs AgentSkills daba207 and ManageAgentSkills 6569af1: scripts/verify_rfc_bundle.py --mask-program ../ManageAgentSkills passed (deploying .gemini/skills/*, .agents/skills.json, .gemini/agents/rfc-implementer.md, and .agents/agents/rfc-implementer.md without .agents/agents.json), scripts/verify_mask_examples.py --mask-program ../ManageAgentSkills passed (2/2 OK), MASK_TEST_PROGRAM=../ManageAgentSkills/mask.py test_strategy_mask_public passed across two consumers (1/1 OK), and scripts/verify_documentation.py --root . reported 0 structural violations. Pre-existing unrelated test_execution_strategy.py::StrategyTests::test_attended_review_is_a_watched_fresh_context_boundary failure is tracked separately on ASK-0147; Windows and live Gemini CLI / Antigravity host loading were not exercised."}}]
---

# ASK-0146: Add Gemini and Antigravity support across AgentSkills

[RFC-ASK-0022](../../rfcs/RFC-ASK-0022-gemini-support.md) owns RFC-ASK-0022-AC01 through RFC-ASK-0022-AC03.
RFC_BASE_SHA: 5bf38528eee751abe7fd5b554674dd0f48330a66
Planned local card: ASK-0146.
External dependency: `ManageAgentSkills:MASK-0157` (`RFC-MASK-0028`, commits `24c5825afab2ead2f2dcb893fde3675d28517f3d`, `88b5bd95d26e824ecbf8be1c7d872c50abb305e2`, `6569af11b2eb3a97a9802974c6f07d3209371e13`).
Separate follow-up for pre-existing unrelated strategy test failure: [ASK-0147](../10-backlog/ASK-0147-attended-review-strategy-assertion.md).

## Verification and execution record

| Criterion | Public check | Outcome | Implementation commit |
|---|---|---|---|
| RFC-ASK-0022-AC01 | Baseline `302cf3d` -> fix `daba207`: strict Gemini CLI loader schema/tool checks on all 9 `.gemini/agents/rfc-*.md` roles and Antigravity contract checks on all 9 `.agents/agents/rfc-*.md` roles; `validate_portable_agents.py --source-only`, `test_render_runtime_adapters`, `test_mask_workflow`, `test_role_migration` (51/51 OK on macOS) | Pass | `daba207ecdb32c017efd2cf5d4d7a925bfe5f78c` |
| RFC-ASK-0022-AC02 | `concept-art-approval-pipeline` (7/7), `wizard` (11/11), `attended-review` (67 passed, 12 skipped, 0 failed); `writing-for-agents` prose check (macOS) | Pass | `faee2709001f07f89e9431aee95a746c7b7b9db7` |
| RFC-ASK-0022-AC03 | Paired committed HEADs (`AgentSkills daba207` + `ManageAgentSkills 6569af1`): `scripts/verify_rfc_bundle.py`, `scripts/verify_mask_examples.py` (2/2), `test_strategy_mask_public` (1/1 across two consumers), `scripts/verify_documentation.py --root .` (`0 structural violations`); macOS only — Windows and live host loading not exercised; pre-existing unrelated `test_execution_strategy.py` assertion tracked separately on `ASK-0147` | Pass | `daba207ecdb32c017efd2cf5d4d7a925bfe5f78c` |
