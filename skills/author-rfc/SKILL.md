---
name: author-rfc
description: Draft or revise RFCs and portable RFC packs, or propose amendments to adopted requirements.
---

# Author an RFC

Default to one compact proposal. Resume from existing artifacts, settled decisions
and open questions. Preserve supplied originals, provenance and authored grouping.
Revise an unadopted working draft directly. For adopted requirements, follow
[Amendments](references/amendments.md) and leave live sources unchanged.
A `Rejected` RFC is terminal. Reconsider the idea in a new RFC.

## Requested artifact

Keep RFC semantics for the original command. When invoked through
`author-spec`, honor the requested artifact. For one card use `author-issue`
without adding an RFC. For a standing specification, use the grounding and
decision steps below and supply an ordinary Markdown diff against the exact
current revision. Include changed behavior, boundaries, checks and open
choices. Keep the source unchanged during drafting. For these two artifacts
hand off the actual draft, scope and checks without an RFC template or ID.
Use the usual RFC path for proposals that need debate.

## Ground and write

Read applicable instructions, available project context, relevant RFCs and the
affected code. Cite decisive sources. Distinguish observed behavior from proposed
changes and surface contradictions. Drafting requires no execution preflight.

Use the [RFC template](assets/rfc.template.md) in the requested location or the
repository's draft area, separate from live trackers. Give the problem, behavior,
boundaries and distinguishing acceptance observations. Keep exact constraints and
numeric defaults. Define each stable criterion ID **once** in the RFC. The binder
counts repeated labels, so refer to behavior by heading within the RFC. Cards and
plans can use the IDs.

Resolve discoverable facts yourself. Ask about a concrete conflict when competing
answers change outcomes, scope, safety, authority, compatibility or a caller's
contract. Mark only the affected scope unready. Leave routine implementation
choices open. Include alternatives and internal design where requested or needed
to decide a tradeoff.

Keep decisions, actual answers and open questions inline. Use a
[decision record](assets/decisions.template.md) for substantial history.
After an agreed change, update affected requirements, acceptance and derived
artifacts. Reopen dependent questions and confirmation only. On interruption,
record the next decision and action where work will resume.

## Conditional work

- **Pack requested, supplied or required during drafting** — Follow the
  [artifact contract](references/artifact-contract.md). Resolve `implement-rfc`
  by name for its offline kit, schema, validator and renderer. If unavailable,
  preserve the draft and name the outstanding artifacts and checks.
- **Interview requested** — Use `grill-rfc` for design challenges or `grill-me`
  for interview mechanics. Carry over scope, answers, open questions, paths
  and coverage. Ordinary drafting needs neither grilling nor blanket confirmation.

## Hand off

Use provisional `RFC-DRAFT-NNNN` for RFCs and `DRAFT-NNNN` for cards. Live allocation, baseline,
claims, execution eligibility and acceptance belong to authorized `implement-rfc`
work. Draft checks and confirmation cannot authorize execution.

Report saved paths, checks, material open choices, actual confirmation scope
and deferrals in the reply. End with a copyable prompt beginning literally with
`/implement-rfc` and the absolute saved RFC path or pack entrypoint. Include
scope constraints and require resolution of open choices before affected work.
Leave the prompt in the reply without launching a session.
