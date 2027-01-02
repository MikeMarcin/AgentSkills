---
name: author-spec
description: Turn a design or request into a spec that is ready to build, with observable checks, the RFCs that deliver it and their issues, in one package for implement-spec. Also drafts just a proposed spec diff on request.
---

# Author a specification

A spec says what people and callers can rely on, when, and how they could tell. It holds no open choices, progress,
assignments or history. Its RFCs build it, and their issues build each RFC. Come back with all three, ready for
`implement-spec`, and stop before anything live changes.

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

1. **Ground it.** Follow `TOOLS/references/drafting.md` with the original request, sources, consumer and any design
   conversation. Reuse what `design-spec` already found and settled.
2. **Write the spec text** as under **Propose a change to a spec** there.
3. **Settle what is open.** Ask the user now, in one message, about choices that only they can make and that change the result. Recommend
   one. Make routine choices yourself and list them. If an answer has to wait, name the part that waits for it and finish the rest.
4. **Write the RFCs** with the `author-rfc` skill, one for each part that can be delivered and judged by itself. It writes each
   RFC's issues with `author-issue`. A small change is one short RFC with one issue.
5. **Save the package** as in `TOOLS/references/packages.md`, with [this README](assets/package.template.md). Run its check until it is complete.
6. **Show it in chat:** the spec diff, the RFCs and issues in order with the checks they deliver, the choices you made, and what
   is open. End with one command, `/implement-spec` and the package's absolute path. Say that starting it accepts the package.

Don't end with a list of possible next steps. Never start the work from here, and allocate no live numbers.

## Asked for less

Only the diff, or no files: do steps 1 to 3 and return the diff with its checks in chat. Say that its RFCs and issues aren't written yet. Another artifact: use
`author-rfc` for a decision or a change without a new promise, and `author-issue` for one issue.

If one of those skills is missing or ambiguous, keep the draft and context, name the gap and leave the
installation unchanged.
