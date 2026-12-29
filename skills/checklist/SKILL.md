---
name: checklist
description: Answer a project's own checklist before accepting a spec or RFC and before merging a finished feature, or set up and edit that checklist.
---

# Checklist

Each project keeps its own questions in
`.mask/skill-config/checklist/project.md`, relative to the project root.
This skill says when and how to answer them.

To create or change that file, read [project setup](references/project-setup.md).

## When to run it

- **Before a spec is accepted.** Drafting and importing do not need it unless
  they also accept the spec. An amendment needs only the questions it affects.
- **Before a feature is merged.** A feature gives a user or caller something
  new, or changes what they can rely on. A bug fix, tidy-up, document or card
  move does not need it, unless the owner or the project's file says so.

## Steps

1. Read the project's file. If it is missing or has no questions, report "No
   checklist: this project has no questions" and offer to set one up. Do not
   make up questions, and do not call this a pass.
2. Take the questions for this moment. A heading may limit some to specs, to
   features or to one kind of work.
3. Answer each one:
   - **For a spec,** from its text and the code it depends on. The spec says
     how, or says it is out of scope. If it says neither, the question is open.
     Reuse an answer from an earlier review of the same version.
   - **For a feature,** from the finished work: everything it adds to the branch
     it will join, including uncommitted work that belongs to it. Run a check if
     its result is missing or older than the last change to what it tests.
   - If an answer relies on formal evidence, check its scope, assumptions
     and mapping to this revision. It cannot stand in for runtime evidence.
     An optional timeout gives no result but need not reopen independent
     answers. A confirmed violation or missing required evidence does.
4. Fix what the answers turn up, within what you were asked to do. Then answer
   the affected questions again.
5. Write the questions and answers where the work is described, such as the
   spec, its card or the pull request. Otherwise put them in your final message.
6. If a question is open, say so and ask the owner before the spec is accepted
   or the feature merged. Answering every question does not itself give
   permission to accept, merge or push.

## What counts as an answer

- One line is enough: the answer and how you know. "Yes, two clients over
  loopback, `net-smoke`, 14 tests." "No, it adds no text a player sees." "Out of
  scope, section 2."
- A bare "yes", "no", "checked" or "does not apply" is not an answer.
- For a feature, "Does it work on X?" means you saw it work on X. Reading the
  code is not enough. If you have not tried it, say "not tried". That question
  is open.
- "Does it need X?" answered yes means the spec requires X, or the feature has
  it. If not, that question is open. So is "Did we do X?" answered no.
- A check that did not run, could not run here, ran no tests or skipped the
  relevant ones has no result. Say so. Never count it as passed. A result noted
  in a card or document counts only if it names the version it tested and
  nothing it covers has changed since.
- If you do not know, write "unknown". That question is still open.
- When something got worse, or a check has no result, only the owner can accept
  that. Quote their words, or leave the question open.
