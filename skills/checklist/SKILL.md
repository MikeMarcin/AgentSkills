---
name: checklist
description: Answer a project's own checklist before merging or landing a finished feature, or set up and edit that checklist.
---

# Checklist

Each project keeps its own questions in
`.mask/skill-config/checklist/project.md`, relative to the project root.
This skill says how to answer them.

To create or change that file, read [project setup](references/project-setup.md).

## Before merging a feature

A feature gives a user or caller something new, or changes what they can rely
on. A bug fix, tidy-up, document or card move does not need the checklist,
unless the owner or the project's file says so.

1. Read the project's file. If it is missing or has no questions, report "No
   checklist: this project has no questions" and offer to set one up. Do not
   make up questions, and do not call this a pass.
2. Look at the whole feature, meaning everything it adds to the branch it will
   join, including uncommitted work that belongs to it.
3. Answer every question from what you can see now in the code, the diff and
   the check results. Run a check if its result is missing or older than the
   last change to what it tests.
4. Write the questions and answers where the feature is described, such as its
   card or pull request. Otherwise put them in your final message.
5. Fix what the answers turn up, then answer the affected questions again.
6. Merge only when every question has an answer and no problem is left open.
   Otherwise say what is open and ask the owner. Running the checklist does
   not itself give permission to merge or push.

## What counts as an answer

- One line is enough: the answer and how you know. "Yes, two clients over
  loopback, `net-smoke`, 14 tests." "No, it adds no text a player sees."
- A bare "yes", "no", "checked" or "does not apply" is not an answer.
- "Does it work on X?" means you saw it work on X. Reading the code is not
  enough. If you have not tried it, say "not tried". That question is open.
- "Does it need X?" answered yes means X is done. If it is not, that question is
  open.
- A check that did not run, could not run here, ran no tests or skipped the
  relevant ones has no result. Say so. Never count it as passed. A result noted
  in a card or document counts only if it names the version it tested and
  nothing it covers has changed since.
- If you do not know, write "unknown". That question is still open.
- When something got worse, or a check has no result, only the owner can accept
  that. Quote their words, or leave the question open.
