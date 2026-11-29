---
schema: "implement-rfc.card.v1"
id: "ASK-0146"
title: "Add Gemini and Antigravity support across AgentSkills"
status: "Done"
rfcs: ["RFC-ASK-0022"]
depends_on: []
external_depends_on: ["ManageAgentSkills:MASK-0157"]
closeout_for: ["RFC-ASK-0022"]
acceptance: [{"criterion":"RFC-ASK-0022-AC01","outcome":"pass","revision":"54daa58a3aa14a36505baef736b4cd90caee9fc8","evidence":{"kind":"command","detail":"Simplified to Antigravity (App and CLI) only (paired with ManageAgentSkills 3187406): render_runtime_adapters.py and prepare_mask_roles.py emit Antigravity custom agents at .agents/agents/rfc-*.md (project) and ~/.gemini/config/agents/rfc-*.md (user) with Antigravity frontmatter and native tool allowlists only (no .gemini/agents/ or .agents/agents.json). validate_portable_agents.py --source-only returned portable source valid; test_render_runtime_adapters + test_mask_workflow + test_role_migration (51/51 OK) passed on macOS."}},{"criterion":"RFC-ASK-0022-AC02","outcome":"pass","revision":"54daa58a3aa14a36505baef736b4cd90caee9fc8","evidence":{"kind":"command","detail":"Updated manage-agent-skills, attended-review, instamat-image-to-pbr, code-simplifier, writing-for-agents, concept-art-approval-pipeline, trellis-image-to-3d, and wizard per writing-for-agents without claiming unverified live host qualification; unit tests passed on macOS across concept-art-approval-pipeline (7/7 OK), wizard (11/11 OK), and attended-review (67 passed, 12 skipped needing external Hub, 0 failures)."}},{"criterion":"RFC-ASK-0022-AC03","outcome":"pass","revision":"54daa58a3aa14a36505baef736b4cd90caee9fc8","evidence":{"kind":"command","detail":"Verified on macOS against paired committed HEADs AgentSkills 54daa58 and ManageAgentSkills 3187406: scripts/verify_rfc_bundle.py --mask-program ../ManageAgentSkills passed (deploying .gemini/skills/*, .agents/skills.json, and .agents/agents/rfc-implementer.md without .gemini/agents/ or .agents/agents.json), scripts/verify_mask_examples.py --mask-program ../ManageAgentSkills passed (2/2 OK), MASK_TEST_PROGRAM=../ManageAgentSkills/mask.py test_strategy_mask_public passed across two consumers (1/1 OK), and scripts/verify_documentation.py --root . reported 0 structural violations. Pre-existing unrelated test_execution_strategy.py assertion is tracked separately on ASK-0147; Windows and live Antigravity host loading were not exercised."}}]
---

# ASK-0146: Add Gemini and Antigravity support across AgentSkills

[RFC-ASK-0022](../../rfcs/RFC-ASK-0022-gemini-support.md) owns RFC-ASK-0022-AC01 through RFC-ASK-0022-AC03.
RFC_BASE_SHA: 5bf38528eee751abe7fd5b554674dd0f48330a66
Planned local card: ASK-0146.
External dependency: `ManageAgentSkills:MASK-0157` (`RFC-MASK-0028`, final implementation commit `3187406f1b04a38a5266d7a7f014c46ca0d52a24`).
Separate follow-up for pre-existing unrelated strategy test failure: [ASK-0147](../10-backlog/ASK-0147-attended-review-strategy-assertion.md).

## Verification and execution record

| Criterion | Public check | Outcome | Implementation commit |
|---|---|---|---|
| RFC-ASK-0022-AC01 | Antigravity-only contract checks on all 9 `.agents/agents/rfc-*.md` roles (no `.gemini/agents/`); `validate_portable_agents.py --source-only`, `test_render_runtime_adapters`, `test_mask_workflow`, `test_role_migration` (51/51 OK on macOS) | Pass | `54daa58a3aa14a36505baef736b4cd90caee9fc8` |
| RFC-ASK-0022-AC02 | `concept-art-approval-pipeline` (7/7), `wizard` (11/11), `attended-review` (67 passed, 12 skipped, 0 failed); `writing-for-agents` prose check (macOS) | Pass | `54daa58a3aa14a36505baef736b4cd90caee9fc8` |
| RFC-ASK-0022-AC03 | Paired committed HEADs (`AgentSkills 54daa58` + `ManageAgentSkills 3187406`): `scripts/verify_rfc_bundle.py`, `scripts/verify_mask_examples.py` (2/2), `test_strategy_mask_public` (1/1 across two consumers), `scripts/verify_documentation.py --root .` (`0 structural violations`); macOS only — Windows and live host loading not exercised; pre-existing unrelated `test_execution_strategy.py` assertion tracked separately on `ASK-0147` | Pass | `54daa58a3aa14a36505baef736b4cd90caee9fc8` |
