---
name: author-rfc
description: Draft, review or revise RFCs and portable RFC packs, or propose amendments to adopted requirements.
---

# Author an RFC

## Requested artifact

Default to one compact RFC. Resume existing artifacts, decisions and open
questions. Preserve originals, provenance and grouping. For review only,
report findings without edits or execution handoff.

From `author-spec`, choose the requested artifact first.

- **Standing specification** — Use **Ground and decide**. Return the proposed
  diff via `author-spec` with changed behavior and boundaries.
- **One issue** — Use `author-issue`. If missing or ambiguous, preserve the
  draft and report the missing tooling. File only on explicit request.

Both paths end here without RFC IDs, templates or a launch prompt.
For a proposal that needs debate, continue below.

## Ground and decide

Read applicable instructions and requirements. Reuse evidence. With
`agent-docs` available, discover unknown owners by need or get context by
consumer path and design task for missing rules. Fill gaps from project guidance
and code. Cite sources, flag contradictions and separate facts, decisions,
assumptions and advice. Skip execution preflight.

Keep mechanisms optional unless the user or a binding constraint requires one.
Before adding one, reuse evidence or trace a case through the existing API
and a caller or test. If bypassing a near fit, show an input, where it fails,
the smallest owner change that supplies the missing result, and what the
caller still does. Say which test result favors each option. Name the owner
of cross-component promises and check the receiving end.

When a failure recurs or exposes a serious gap, carry it and a similar
supported case into the observable checks. Say where each result must be
visible. Keep proposed tooling outside the contract unless required.

For proposed formal work, keep the observable property in the contract
and exploratory methods outside it. Only an explicit requirement makes
formal evidence an exit condition. Then state its scope, assumptions,
bounds, expected result and how to check the real caller. If available,
use `formal-verification` for the details within drafting authority.

For a changed premise, update only affected requirements, checks and artifacts.
Reopen only dependent choices and confirmation. Keep each open comparison
outside the contract with its reason, source, test and deciding result.

Resolve discoverable facts yourself. Ask about conflicts affecting outcomes,
scope, safety, compatibility, authority or caller contracts. Mark only
affected scope unready. Leave routine choices open. Include internal design
or alternatives when requested or needed for a tradeoff.

## Write or revise an RFC

Use the [RFC template](assets/rfc.template.md) away from live trackers, in
the requested location or draft area. Revise unadopted drafts directly. For
adopted requirements follow [Amendments](references/amendments.md) and leave
live sources unchanged. Reconsider rejected ideas in a new RFC.

Preserve exact constraints and numeric defaults. Give distinguishing
acceptance observations. Define each criterion ID **once** in the RFC.
The binder counts repeated labels. Use headings for internal references.
Cards and plans may use IDs. Use provisional `RFC-DRAFT-NNNN` and
`DRAFT-NNNN` for RFCs and cards.

Keep decisions, actual answers and open questions inline. Use a
[decision record](assets/decisions.template.md) for long histories.
On interruption, record the next decision and action.

- **Pack requested, supplied or required** — Follow the
  [artifact contract](references/artifact-contract.md). Resolve `implement-rfc`
  by name for its offline kit. If unavailable, preserve the draft and list
  pending artifacts and checks.
- **Interview requested** — Use `grill-rfc` for design challenges or `grill-me`
  for interview mechanics. Carry scope, answers, open questions, paths and
  coverage. Ordinary drafting needs neither grilling nor confirmation.

## Hand off a completed RFC or pack

Report paths, checks, open choices, confirmation scope and deferrals.
End with a copyable prompt starting `/implement-rfc` and the absolute
saved RFC path or pack entrypoint. Include scope and require open choices
resolved before affected work. Skip it for a partial edit or interview.
Leave live allocation, baseline, claims and acceptance to authorized
execution. Never start a session here.
