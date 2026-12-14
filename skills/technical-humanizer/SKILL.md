---
name: technical-humanizer
description: Edit, humanize or review existing technical prose — docs, API guides, design notes, release notes, PR notes and technical manuscripts — for engineering precision, natural voice and evidence-based claims.
---

# Technical humanizer

Make the lightest edit that lets the reader understand the technical claim and
its consequences. Plain, neutral prose is often the right voice for reference,
API and design writing — do not inject casual personality, chatty asides or
dramatic "not just X, it's Y" contrast formulas to sound human. Keep the
author's voice, audience and level of disclosure. Use a supplied sample for
rhythm, vocabulary and formality. Preserve identifiers, terms of art, paths,
commands, measurements, citations and code blocks. Change code only on request.

## Choose the register and stance

Follow explicit directions across the passage unless the user specifies sections.
Otherwise infer the purpose and stance of each section independently.

- **Neutral reporting** describes a contract, mechanism, result or uncertainty.
  Use it by default for reference material and evidence.
- **Advocacy** makes a recommendation or defends a choice. Give the reason, the
  conditions under which it holds and the costs or failure cases that limit it.

For programming books and manuscripts, default to the precise, practical, slightly
conversational register of a mid-2000s professional programming book. Retain a
blog's first person or a lab note's experimental sequence. In a PR or message,
lead with the decision, blocker or ask. Write current behavior in documentation
and reserve change history for material such as migrations and release notes.

## Edit for meaning

- In an explanation, name the operation, owner, assumption or tradeoff the
  reader needs. For an API, make caller obligations and lifetimes explicit.
  For a bug, identify the violated assumption. In a tutorial, preserve guided
  practice. Put conditions and warnings before instructions and verified
  results after them. Keep required and optional actions distinct.
- Replace praise with the mechanism **only when the evidence supplies it**.
  “The scheduler assigns jobs to workers, improving throughput” can become
  “The scheduler assigns jobs to workers” if throughput was never measured.
  If all you know is that a manager coordinates state, leave that claim narrow.
  A hedge cannot supply a missing mechanism. Flag conflicts with inspected evidence.
- Check the scope of “only”, negation, pronouns and combinations of conditions.
  “Only the caller releases the buffer” assigns responsibility. “The caller
  releases only the buffer” limits what gets released. Preserve uncertainty
  where the source cannot resolve the difference.
- Cut empty introductions, unsupported authority, repeated assertions of
  significance, synonym cycling and generic conclusions. Read neighboring
  paragraphs together: repeated openings or identical setup/closing sentences
  can hide what each paragraph contributes. Keep stable terminology, parallel
  definitions, teaching recaps and intentional repetition. A single passive
  sentence or punctuation choice tells you little.

Start with wording and rhythm. Reorder sentences when cause and effect are
obscure. Rebuild around definitions, invariants and consequences only when
the argument needs it. Check the result against the original conditions,
exceptions, evidence and degree of certainty.

## Return the edit

Unless the user wants prose alone, report the stance in your reply — never
inside the edited document. If it varies, map section headings or short passage
labels to stances. For a review, give a brief low/medium/high assessment of
formulaic phrasing and technical substance, quote the decisive issues and name
any missing concrete detail (call site, invariant, failure mode or measurement)
rather than polishing empty claims. Include the rewrite unless the user
requested review only (for long reviews, rewrite decisive excerpts). Keep
useful headings and lists, and leave commentary out of the deliverable.
