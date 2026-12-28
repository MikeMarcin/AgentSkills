---
name: author-spec
description: Draft or revise a standing behavior specification, including a proposed diff and observable checks.
metadata:
  forwards-to: author-rfc
---

# Author a specification

Resolve `author-rfc` by name in the selected installation. Read its SKILL.md
and follow **Requested artifact** with the original arguments, sources,
consumer and any design conversation or handoff. If the companion is
missing or ambiguous, preserve the draft and context, report the gap
and leave the installation unchanged.

Default to a standing specification. Identify the current path and revision.
For a first specification, identify the proposed path and show an addition.
Return a proposed Markdown diff with checks. Keep open choices and their
evidence alongside the diff, outside the proposed contract. Preserve
unaffected cases. When dropping behavior, state why and how existing callers
should migrate. Leave live guidance unchanged. For an explicit issue or
proposal, use that artifact's path instead. Drafting grants no execution
authority.
