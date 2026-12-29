---
schema: "implement-rfc.card.v1"
id: "ASK-0227"
title: "Require publication and coverage evidence in fleet guidance"
status: "Done"
rfcs: ["RFC-ASK-0002"]
depends_on: []
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"f7457e19a73866a1d6becb9aa92e26635ac701a5","evidence":{"kind":"observation","detail":"Compared management instructions with the MASK-0165 fleet upgrade surface. The procedure covers zero-upgrade comparison, explicitly scoped coverage, safe publication and restoration, individual holds and verification after apply."}},{"criterion":"AC2","outcome":"pass","revision":"f7457e19a73866a1d6becb9aa92e26635ac701a5","evidence":{"kind":"observation","detail":"The offline skill_evals.py check accepted 33 suites and 121 task cases, including the new divergence case. Both disposable public CLI scenarios passed via scripts/verify_mask_examples.py against the selected MASK checkout."}}]
---

# Require publication and coverage evidence in fleet guidance

Follow-up to the management skill. Source base `0ec99c860c9c964d92004e47455ccb76be497f59`.

- AC1. Teach the reviewed project workflow, including local-only work, pins,
  missing grants, publication, exact restoration and independent verification.
- AC2. Exercise the public examples and add an offline evaluation for a
  misleading zero-change preview. Check against the MASK-0165 interface.
