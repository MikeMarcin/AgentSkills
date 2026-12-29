---
name: grill-rfc
description: Challenge an RFC or proposed amendment in an interview and keep its draft artifacts aligned with the answers.
---

# Grill an RFC

Resolve `grill-me` for the interview and `author-rfc` for the draft, including
its pack or amendment procedure when applicable. Both are required for the
full workflow. If either is unavailable, name the missing part, preserve the
draft and answers, and continue only the independent analysis.

Resume with scope, paths, decisions, open questions and requested coverage.
For an interview without edits, return proposed changes in conversation.
For adopted material use the amendment path and leave live sources unchanged.
A `Rejected` RFC stays closed.

## Find decisions the draft leaves implicit

Compare the proposal with code, existing requirements and domain language.
Use concrete counterexamples to test the relevant boundaries.

- What can a caller observe? Are ownership, terms, exclusions, numeric defaults
  and interfaces consistent across components?
- What remains after invalid input, interruption, concurrency or retry?
  How do existing users, data and active work survive migration or rollback?
- Which observable failure would each acceptance criterion catch? Is the
  required evidence obtainable?
- If a model or proof is cited, could it pass while the caller fails?
  Challenge reachability, bounds, assumptions and one omitted behavior.
- Can each milestone deliver a usable outcome with its stated dependencies?
  Preserve authored grouping and exits. Account for undecomposed requirements
  separately from behavior nobody has decided.

Follow `grill-me` for question order, explicit answers and final confirmation.
Cover material choices in scope. Go deeper on internals when requested.
After **each answered round**, propagate settled answers to the affected
decisions, requirements and acceptance within the requested edit scope.
For packs, update affected cards and canonical milestone JSON, then regenerate
the view. Leave unanswered options open. Reconfirm only changed branches.
The ongoing interview already covers the interview step in `author-rfc`.

Report the version and scope actually covered. Leave unresolved decisions
unready without blocking independently ready milestones. Grilling is optional
and adds no implementation gate.
