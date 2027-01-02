---
name: author-rfc
description: Draft an RFC together with its issues, review or revise RFCs and portable RFC packs, or propose amendments to adopted requirements.
---

# Author an RFC

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

## Requested artifact

Default to one compact RFC with its issues. Resume existing artifacts, decisions and
open questions. Preserve originals, provenance and grouping. For review only,
report findings without edits or execution handoff.

An RFC is one change that can be delivered and judged by itself: what changes, why this
way, and how to tell that it's done. What holds from day to day belongs in a
spec, and each piece of work in an issue.

- **New or changed behavior, without a decision to debate** — That is a spec. Use `author-spec`,
  which comes back here for its RFCs.
- **Only the text of a spec change** — Follow **Propose a change to a spec** in
  `TOOLS/references/drafting.md` and return the diff with its checks.
- **One issue** — Use `author-issue`. If missing or ambiguous, preserve the
  draft and report the missing tooling. File only on explicit request.

The last two end here without RFC IDs, templates or a launch prompt.
For an RFC, follow `TOOLS/references/drafting.md` and continue below.

## Write or revise an RFC

Use the [RFC template](assets/rfc.template.md) away from live trackers, in
the requested location or draft area. Revise unadopted drafts directly. For
adopted requirements follow [Amendments](references/amendments.md) and leave
live sources unchanged. Reconsider rejected ideas in a new RFC.

If the decision would change a lasting promise, include the proposed spec change
with its checks, or link to it. Without a spec for that promise, propose the
addition. A one-time change that leaves no promise needs neither.

Preserve exact constraints and numeric defaults. Give distinguishing
acceptance observations. If a spec has the check, name it, such as `docs/export.md` EXP-3, instead
of repeating it. Define each criterion ID **once** in the RFC.
The binder counts repeated labels. Use headings for internal references.
Cards and plans may use IDs. Use provisional `RFC-DRAFT-NNNN` and
`DRAFT-NNNN` for RFCs and cards.

## Write its issues

Once it's clear what will be done, split the RFC into issues with the `author-issue` skill, at least one. Each has one result
that one owner can finish and prove. Pass on `--rfc`, `--id`, `--after` for what has to come first, and `--spec` for the checks. Together they
cover every criterion. Carry open comparisons and the existing code to use or extend into the issues they affect.

Leave the issues out while the RFC still asks which way to go, and say that they follow from the answer. Leave them out too if only the text was asked for.

Save the RFC and its issues as in `TOOLS/references/packages.md`, or where the user asked. Without a place to save, show them in chat.

## Keep the record

Keep decisions, actual answers and open questions inline. Use a
[decision record](assets/decisions.template.md) for long histories.
On interruption, record the next decision and action.

- **Portable pack requested, supplied or required** — Follow the
  [artifact contract](references/artifact-contract.md) with the offline kit in
  `TOOLS/examples/milestone-plans/`. A package for `author-spec` doesn't need it.
- **Interview requested** — Use `grill-rfc` for design challenges or `grill-me`
  for interview mechanics. Carry scope, answers, open questions, paths and
  coverage. Ordinary drafting needs neither grilling nor confirmation.

## Hand off a completed RFC or pack

When `author-spec` asked for the RFC, go back to it with the paths and open choices.

Otherwise report paths, checks, open choices, confirmation scope and deferrals.
End with a copyable prompt starting `/implement-rfc` and the absolute
saved RFC path or pack entrypoint. Include scope and require open choices
resolved before affected work. Skip it for a partial edit or interview.
Leave live allocation, baseline, claims and acceptance to authorized
execution. Never start a session here.
