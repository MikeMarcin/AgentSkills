---
schema: implement-rfc.card.v1
id: ASK-0162
title: Keep generated link inventories out of routine RFC context
status: "Done"
rfcs: []
depends_on: []
metadata: {"reservation":"docs/issues/_reservations/ASK-0162--ASK-0162--ee243b387574.json","strategy":"direct"}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"ccc1ed07fcfbcf348c7eb0f90f37d59a082c2468","evidence":{"kind":"command","detail":"test_project_config used a shared skill link with two consumers, preserved every other config field, and displayed 1000 roots as one count. Text and --json matched the prior CLI byte for byte on two consumers."}},{"criterion":"AC2","outcome":"pass","revision":"ccc1ed07fcfbcf348c7eb0f90f37d59a082c2468","evidence":{"kind":"command","detail":"test_project_config rejected an invalid omitted path before output and kept the complete inventory in memory and on disk. test_personal_binding selected the external tracker rules. test_issue_board and live read-only Markdown enumeration passed."}},{"criterion":"AC3","outcome":"pass","revision":"ccc1ed07fcfbcf348c7eb0f90f37d59a082c2468","evidence":{"kind":"command","detail":"test_instruction_paths, test_render_runtime_adapters and test_execution_strategy passed for compact startup and retained rules. validate_portable_agents.py --source-only and skill_evals.py check passed. Live host loading was outside this source change."}}]
---

# Compact RFC project context

- AC1. Show resolved consumer facts and link-root count without expanding the
  inventory. Preserve every other rule and the existing CLI modes.
- AC2. Validate all entries before display. Keep board inputs complete and
  isolate separate project and personal consumers.
- AC3. Guide coordinators and engineering roles to the compact view, retain
  project rules and allow targeted inspection of paths for link work.
