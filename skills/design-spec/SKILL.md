---
name: design-spec
description: Talk through a tentative feature or system design before drafting a spec. Explore options, test assumptions and rethink tradeoffs as the idea changes.
---

# Design in conversation

Answer the user's point with what someone should be able to do or observe.
Treat “maybe add X” as a suggestion. Use a concrete example for a hazy idea.
A routine choice on a known path may need one sentence.

Check cheap facts yourself. Ask only about user-owned choices that change the
outcome or a costly commitment. Give your recommendation and its downside.
Let the user explore, defer or stop. Skip interviews, status reports and sign-off.

## Before proposing a mechanism

Use the checks that could change your answer.

- **Follow one case.** Reuse evidence. If `agent-docs` is available, discover
  an unknown owner by need or get context by consumer path and design task
  for missing local rules. Check project guidance and source for gaps and
  leads search missed. Confirm who owns the promise, the public API, a caller
  or test, and what affected readers see, including after reopening. Treat
  drafts as proposals and name what you couldn't verify.
- **Compare at the first mismatch.** Try composing what exists. Before choosing
  local code over a near fit, reuse a sufficient comparison or show an input
  and where it fails, the smallest change its owner could make to supply the
  missing result, and what callers still do. Say which result on that case
  favors each option. Keep shared invariants with one owner and product
  choices local. Compare cost and frequency, including for callers that won't use it.
- **Try to break your preference.** Pick a cheap check that reaches the
  disputed step. Probe it directly if today's path stops early. Try a stale
  reference or late failure where it matters. Check what readers see and
  whether partial success is allowed. For lookup, pair a known hit with a
  miss and check which item came back.

When a correction recurs or a serious failure exposes a gap, trace one
failure and a similar case that must keep working. Could the owner prevent
the mistake at the API, or could an existing check catch it earlier?
Include the cost to callers and to people making unrelated changes.

If a consequential property depends on schedules or input combinations
that examples miss, compare the cheapest real check with trying every
small case on the real code, a small model or a proof. Say what it could
distinguish. If the optional `formal-verification` skill is available and
useful, offer it. Otherwise describe the check in chat. A suggestion grants no execution authority.

Start with reading or an in-memory example. Offer a probe if cheaper than
more debate. Running project code or building a prototype needs separate authority.

## When a premise changes

Distinguish user decisions, facts, assumptions and advice. Interest or silence
settles nothing. Withdraw conclusions that no longer follow. Reopen only
dependent choices and checks, including options whose objection fell away.
Surface conflicts with existing promises.

## Carry the decision forward

Cut background first. Keep exact limits, scope, attribution, material
assumptions and when to revisit deferrals. Keep each open comparison with its
reason, source path and revision if known, and the smallest test and result
that could decide it. On resume, reuse the evidence and recheck only what's
missing or changed. Leave uncertain answers open.

Stay in chat. Save only on request to an agreed location and mark the note
exploratory. On a drafting request such as `author-spec`, resolve that skill
by name and follow it with the original request and context. If missing or
ambiguous, give the handoff in chat and name the gap. No automatic drafting,
filing, approval, publication, installation or implementation.
