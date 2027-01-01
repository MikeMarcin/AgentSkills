---
name: author-rfc
description: Draft, review or revise RFCs and portable RFC packs, or propose amendments to adopted requirements.
---

# Author an RFC

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

## Requested artifact

Default to one compact RFC. Resume existing artifacts, decisions and open
questions. Preserve originals, provenance and grouping. For review only,
report findings without edits or execution handoff.

An RFC records a decision: should something change, and why this way. What
holds from day to day belongs in a spec, and live work in issues.

- **A standing specification** — Follow **Propose a change to a spec** in
  `TOOLS/references/drafting.md` and return the diff with its checks.
- **One issue** — Use `author-issue`. If missing or ambiguous, preserve the
  draft and report the missing tooling. File only on explicit request.

Both end here without RFC IDs, templates or a launch prompt.
For a proposal that needs debate, follow `TOOLS/references/drafting.md`
and continue below.

## Write or revise an RFC

Use the [RFC template](assets/rfc.template.md) away from live trackers, in
the requested location or draft area. Revise unadopted drafts directly. For
adopted requirements follow [Amendments](references/amendments.md) and leave
live sources unchanged. Reconsider rejected ideas in a new RFC.

If the decision would change a lasting promise, include the proposed spec change
with its checks, or link to it. Without a spec for that promise, propose the
addition. A one-time change that leaves no promise needs neither.

Preserve exact constraints and numeric defaults. Give distinguishing
acceptance observations. Define each criterion ID **once** in the RFC.
The binder counts repeated labels. Use headings for internal references.
Cards and plans may use IDs. Use provisional `RFC-DRAFT-NNNN` and
`DRAFT-NNNN` for RFCs and cards.

Keep decisions, actual answers and open questions inline. Use a
[decision record](assets/decisions.template.md) for long histories.
On interruption, record the next decision and action.

- **Pack requested, supplied or required** — Follow the
  [artifact contract](references/artifact-contract.md) with the offline kit in
  `TOOLS/examples/milestone-plans/`.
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
