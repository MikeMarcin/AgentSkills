---
name: grill-me
description: Stress-test a plan, idea or decision through an interactive interview. Use grill-rfc for interviews that revise RFC drafts.
---

# Grill me

Stay in conversation unless the user requests artifacts or a calling skill
owns them. On resume, recover the scope, settled answers and pending questions.

1. Map which decisions depend on which facts or answers. Investigate facts
   yourself. Show conflicting constraints with a concrete scenario. Distinguish
   what you observed, what you recommend and what the user decided.
2. Ask up to **three independent questions** per round, one at a time if
   requested. Resolve prerequisites first. Include a recommendation and
   its tradeoff.
   Phrase yes/no questions so “yes” accepts the recommendation. Give named
   options for distinct alternatives. Save dependent questions for later.
3. Use a question tool or conversation. Wait for explicit answers. Never set
   `autoResolutionMs` or count silence, a default or an empty response as assent.
   If a tool cannot keep the question pending, ask in conversation. A partial
   answer settles only that part. Continue independent investigation.
4. After each round, update rationale, consequences and remaining questions.
   A changed answer reopens dependent decisions and affected confirmation.
   Pass changes and coverage to the artifact owner. Preserve pending questions
   and partial answers through interruptions.

Stop probing once material decisions in the requested scope are settled or
explicitly deferred with their consequences understood. For focused interviews,
identify coverage and material gaps elsewhere. Summarize scope, decisions,
tradeoffs and deferrals. Ask for confirmation and wait. Bind it to that version
only. The interview grants no publication or implementation authority and adds
no gate to separately authorized work.
