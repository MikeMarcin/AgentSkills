---
name: author-spec
description: Draft or revise a standing behavior specification, including a proposed diff and observable checks.
---

# Author a specification

A spec says what people and callers can rely on, when, and how they could tell.
It holds no open choices, progress, assignments or history. Propose a change
to one and stop before the live spec changes.

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

Follow `TOOLS/references/drafting.md` with the original request,
sources, consumer and any design conversation or handoff. Return the proposed
diff with its checks as described under **Propose a change to a spec**. Save
files only where the user asked for them.

If the user names another artifact, draft that instead. Use `author-issue` for
an issue and `author-rfc` for a decision that needs debate. If that skill is
missing or ambiguous, keep the draft and context, name the gap and leave the
installation unchanged.

A draft grants no authority to build, file or accept anything. Add no RFC
number, template or launch prompt.
