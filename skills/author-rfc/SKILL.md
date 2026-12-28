---
name: author-rfc
description: Draft, review or revise RFCs and portable RFC packs, or propose amendments to adopted requirements.
---

# Author an RFC

## Requested artifact

Default to one compact RFC. Resume from existing artifacts, settled answers
and open questions. Preserve supplied originals, provenance and grouping.
For review only, report findings without editing or handing off to execution.

When called by `author-spec`, choose the requested artifact first.

- **Standing specification** — Use **Ground and decide** below, then return
  the proposed diff via `author-spec`. Include changed behavior and boundaries.
- **One issue** — Use `author-issue`. If missing or ambiguous, preserve the
  draft and report the missing tooling. File only on explicit request.

Both paths end here without RFC IDs, RFC templates or a launch prompt.
For a proposal that needs debate, continue with the RFC workflow.

## Ground and decide

Read applicable instructions, project context, relevant requirements and
affected code. Cite decisive sources and surface contradictions. Separate
observations, explicit decisions, assumptions and recommendations.
Drafting needs no execution preflight.

Keep suggested mechanisms optional unless the user or a binding constraint
requires one. Before adding a new one, reuse current evidence or trace a
case through the existing API and a caller or test. Where does it first
fail? Could its owner cover that gap with a smaller change? For a promise
across components, name its owner and check it at the receiving end.

When an answer changes, revise affected requirements, checks and derived
artifacts. Reopen only dependent choices and confirmation. Even in a short
draft, keep unresolved alternatives, the source pointer and deciding test
together, outside settled requirements.

Resolve discoverable facts yourself. Ask about concrete conflicts that change
outcomes, scope, safety, compatibility, authority or a caller's contract.
Mark only affected scope unready. Keep routine implementation choices open.
Include alternatives or internal design when requested or needed for a tradeoff.

## Write or revise an RFC

Use the [RFC template](assets/rfc.template.md) in the requested location or
draft area, separate from live trackers. Revise unadopted drafts directly.
For adopted requirements, follow [Amendments](references/amendments.md) and
leave live sources unchanged. Reconsider a rejected idea in a new RFC.

Preserve exact constraints and numeric defaults. Give distinguishing
acceptance observations. Define each stable criterion ID **once** in the RFC.
The binder counts repeated labels. Refer to behavior by heading inside the
RFC. Cards and plans may use IDs. Use provisional `RFC-DRAFT-NNNN` and
`DRAFT-NNNN` for RFCs and cards.

Keep decisions, actual answers and open questions inline. Use a
[decision record](assets/decisions.template.md) for substantial history.
On interruption, record the next decision and action.

- **Pack requested, supplied or required** — Follow the
  [artifact contract](references/artifact-contract.md). Resolve `implement-rfc`
  by name for its offline kit. If unavailable, preserve the draft and identify
  outstanding artifacts and checks.
- **Interview requested** — Use `grill-rfc` for design challenges or `grill-me`
  for interview mechanics. Carry over scope, answers, open questions, paths
  and coverage. Ordinary drafting needs neither grilling nor confirmation.

## Hand off a completed RFC or pack

Report saved paths, checks, open choices, actual confirmation scope and
deferrals. End with a copyable prompt beginning literally with `/implement-rfc`
and the absolute saved RFC path or pack entrypoint. Include scope constraints
and require resolution of open choices before affected work. A partial edit
or interview round needs no launch prompt. Leave live allocation, baseline,
claims and acceptance to authorized execution. Never start a session here.
