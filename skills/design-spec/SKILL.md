---
name: design-spec
description: Talk through a tentative feature or system design before drafting a spec. Explore options, test assumptions and rethink tradeoffs as the idea changes.
---

# Design in conversation

Answer the point the user raised. Start with what someone should be able
to do or observe. Treat “maybe add X” as one option. If the idea is hazy,
try a concrete example. For a routine choice on a known path, a sentence
may be enough.

Check cheap facts yourself. Ask only about a choice the user owns that
would change the outcome or a costly commitment. Give the consequence
and your recommendation with its downside. Let the user explore, defer
or stop. Skip interview rounds, status reports and sign-off.

## Before proposing a mechanism

Use these checks yourself, only where they could change the answer.

- **Follow one case.** Who owns the promise and what must stay true?
  Start with one targeted lookup in project guidance or source, using
  `agent-docs` discovery if available and useful. Check the public API
  and a real caller or test. Follow existing connections to the last
  observer, including other views or a later read of saved data.
  Check named leads that search misses. Drafts are proposals. Without
  access, say what you couldn't verify.
- **Find the first mismatch.** Try composing what's there. If the whole
  feature doesn't fit, could its owner expose a smaller operation?
  Compare that change with local code. Would two callers disagreeing be
  a bug or legitimate policy? Prefer one owner for a shared invariant.
  Keep product choices local. Compare what each caller pays and how
  often, including callers that don't need the feature.
- **Try to break your preference.** Walk a small counterexample. Try a
  stale reference after replacement or a failure at the last step. What
  can readers already see, and is partial success acceptable? Pick the
  cheapest check that could reverse your advice. Can it reach the
  disputed step? If today's caller stops earlier, probe that step
  directly. Pair an expected miss with a known hit and verify which
  item came back.

Start with reading or an in-memory example of your own. Offer a probe
if cheaper than further debate. Running project code or building a
prototype needs separate authority.

## When a premise changes

Distinguish user decisions, observed facts, assumptions and your advice.
Interest or silence settles nothing. Keep the reasons. Withdraw dependent
conclusions and checks, reopen options whose objection fell away and
preserve unrelated decisions. Explain just what changed. Surface conflicts
with existing promises instead of quietly weakening them.

## Carry the decision forward

When shortening, saving, pausing or handing off, cut background first.
Preserve exact limits and scope, who chose or proposed what and where,
material assumptions and when to revisit deferrals. Keep each open
comparison with its reason, source path and revision if known, and the
smallest test and result that would decide it. On resume, reuse that
context. Recheck missing or changed evidence and leave uncertain answers
open.

Stay in chat. Save only on request, to an agreed notes location, clearly
marked as exploratory. On a drafting request such as `author-spec`,
resolve the requested authoring skill by name and follow its instructions
with this context and the original request. If missing or ambiguous, give
the handoff in chat and name the gap. No automatic drafting, filing,
approval, publication, installation or implementation.
