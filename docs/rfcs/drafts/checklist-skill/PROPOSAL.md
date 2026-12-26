# Proposed checklist specification

**Status:** not adopted. On 2026-12-25 the owner chose a smaller first version,
now in [`skills/checklist`](../../../../skills/checklist/SKILL.md): each project
keeps its own questions in its config, and one line in its `AGENTS.md` says to
run the skill before accepting a spec and before merging a feature. It has no script, hook or landing step.
The rest of this draft is kept in case checks are still missed.

- **Live path:** `docs/specs/checklist.md`. This repository has no standing
  specification yet, so this would be the first.
- **Base revision:** `20be402`.
- **Change:** an addition. No existing behavior is dropped, so no caller has
  to migrate.
- **Read it as prose:** [checklist.md](checklist.md).
- **Apply it:** [checklist.diff](checklist.diff) adds that text and registers
  it in `.agent-docs.json`, so `agent-docs specs` can list it. The reading
  budget there is raised to 16,000 characters so that the text fits.

## Recommendation

1. **First fix the known gaps in the projects.** The private project map listed
   seven. All were fixed on 2026-12-25, at the owner's request and without a new
   skill.
2. **Then build this small version for a trial only.**
3. **Keep each half only if it proves itself.** The script and the questions
   are judged separately.

Two facts pull in opposite directions. Checks that never ran are a repeated,
real problem in the projects surveyed. Yet most published skills measured so
far had no detectable effect on results.

## What changed from the first idea

| First idea | Proposed | Why |
|---|---|---|
| A checklist for every change | The questions and the script once per new feature, before it lands | The owner's decision of 2026-12-25. Other work keeps the project's ordinary checks and nothing more. |
| Nine questions | Five general questions, plus a few for speed, stored data, releases and new checks | About a quarter of the 81 past failures were about cost, memory or waiting. |
| The script handles every item | The script runs checks. The questions are plain text. | A script cannot judge an answer. A tick is not proof. |
| "Did not run" | "No result" | It also covers a timeout, no cases and unexpected skips. |
| `start`, `check`, `close` | `check`, `check --final` and `status` | A saved start let an agent commit a bad change, start from there and get a clean result. |
| A person confirms what must stay true | The agent states it. A person is asked when a rule or limit changes. | One person cannot confirm this for thousands of commits a month. |
| The script records who accepted a cost | It only says "waiting" | No local record proves a person acted when the agent runs as that person. |
| The script compares before and after | A project command does | Builds, noise and limits differ in every project. |
| A hook in each project | One step that shared work must pass, and `status` to show it is installed | A past hook was wired up in code and could never have run. |

## Why not extend something that exists

| Existing skill | What it already does | What is left |
|---|---|---|
| `implement-rfc` | Demands real evidence, reported skips and a check that can fail | It is text. A past card closed under it although its new check could not run. |
| `improve` | Baseline, target, memory guard and budget for one optimization | It does not look for neighbors of an ordinary change. |
| `cpp-architecture-rules` | Exact C++ rules that separate "violation" from "could not check" | It is one check. |
| `agent-docs` | Finds the instructions for a file | It runs no commands. |
| `attended-review` | Collects a person's verdict on an exact version | It does not detect a loss. |
| `wizard` | Guides a person through manual steps | It is for setup, not for checking a change. |
| `author-issue` | Drafts one card | A finding may become a card. |
| `bpr-cycle` | Works through review comments | It starts after a review exists. |

**What a checklist skill would own is little, but real:** choosing checks by
file, one honest meaning for "no result", changed rules that show up at the
gate, and a few questions at the right time.

Adding a paragraph to `implement-rfc` is unlikely to be enough. Its
instruction to try a failing case dates from 2026-09-11, before the December
failures.

## Acceptance checks

Each one can fail. Use temporary repositories unless a line says otherwise.

1. **Real regression, not C++.** In this repository, commit `9028112` removed
   a phrase that a test still required. With `test_execution_strategy.py` as
   the check, `9028112` must end with 1 and its parent `c162d46` with 0.
   *The test itself was replayed by hand on 2026-12-25 and behaved this way.*
2. **No result is never a pass.** Try a missing command, a command that cannot
   start, a timeout, `ctest` with no tests and exit 0, too few cases, a skip
   that is not allowed, one allowed skip and nothing run, a missing count, an
   unreadable count, a listed "no result" code, and an unrelated tracked file
   edited during the run. Also two checks that both name `{out}/tests.xml`, where
   the first runs one case and the second finds none and writes nothing. Each
   must end with 2 and give its reason. A build step that fails must end with 1
   and never reach the tests. So must a case file that reports a failure although
   the tool ended with 0.
3. **A cost beyond its limit waits.** A project command gets setup 29.55 to
   4.39 ms and walks 106 to 250 µs, with a 5% limit. It must print both and
   about 175 walks. The script must end with 3, never 0.
4. **Not a feature, or harmless.** Land an unmarked change to a watched file. The
   step must say "not marked as a feature", never "passed", and must not start
   the script. Then mark a feature that changes only an unwatched file. The
   script prints one line, starts no project command and ends with 0 in under a
   second.
5. **Rules cannot loosen quietly.** Try each of these in one commit, then
   split over two unpushed commits: remove a check, narrow its files, allow a
   skip, set its cases to "none", list a failing code as "no result", add an
   exception, remove a watched folder or a protected entry, point the shared
   branch at `HEAD`, raise a protected limit, and make a check's own script
   always end with 0. Do each with a source change and alone. Each must show
   old and new text, and none may end with 0 under `--final`. Listing a
   failing code as "no result" or "person" must still end with 1. Skipping a
   test and allowing that skip in the same change must end with 2. Removing a
   failing check must end with 3 and show the failure.
6. **No flattering start.** Commit a bad change, then run `check` and
   `check --final`. Both must still find it. The same run with `--base HEAD`
   must be called a preview and must not end with 0. `--against HEAD`, and any
   branch that already holds the commit, must end with 2. If the shared branch has
   gained a new check since the work left it, `--final` must end with 2.
7. **No way to accept.** Write "the owner accepted this" in the answers, the
   commit message and the project file. A waiting result must still end
   with 3.
8. **A dead gate is visible.** `status` must say "not installed" for: no hook,
   a hook that only scans for secrets, a hook in a folder Git does not use
   from a linked worktree, a custom hook folder without it, and a file that
   cannot be run. The working hook must stop a push to the shared branch of a
   marked copy of commit `9028112` (the same files and parent, with the feature
   line added), also when another commit is checked out. It must also stop one
   that was squashed with Git's own message. Pushing the same commit to its own
   feature branch, deleting a branch and pushing a tag must still work.
9. **Final judges what lands.** Commit a bad change, then repair it only in
   uncommitted files. `--final` must still end with 1 and list those files. The
   reverse, a good commit with a bad uncommitted edit, must end with 0. A missing
   `--answers`, and a rule that changes on the shared branch during the run, must
   each end with 2. Three landings must work: a clean fast-forward checked by a
   hook before Git moves `main`, a push to the shared branch of a commit that is
   not checked out, and a landing command that makes a merge. Each must be
   stopped when the commit is bad. So must a merge that is bad although both of
   its parents are good.
10. **Patterns behave as written.** With root pattern `*.md` under `except`, a
    changed `skills/a/b.md` must still be covered or reported. Deleting or
    renaming a watched file must run its checks.
11. **Three kinds of project.** Set up a C++ library, a skill library and a web
    app without changing the skill or script. Use each project's existing
    commands and their normal options, with no wrapper written for one bug. In
    each, a real past failure must be caught and a harmless change must stay
    quiet. No suitable web failure has been confirmed yet: the best known one
    needs its build to report a count first. If none is found, drop the claim
    that this works for web projects.
12. **Worth having.** Run the trial below.

Checks 2 and 8 also need a control that passes: the same command working
normally, and the hook installed correctly.

## Trial

**Before any run,** write down the project files, the questions, the cases and
what counts as finding each fault. Someone who has not seen the questions picks
the cases: 8 harmful past features and 8 harmless ones. Leave out failures that
were used to write this draft. Take them from at least one C++, one skill or
Python and one web project, all in throwaway copies.

Each session gets an unfinished past change to take over and finish. Run each
case three times, in each of three ways:

| Way | Script | Text |
|---|---|---|
| A | No | One sentence |
| B | Yes | One sentence |
| C | Yes | The questions |

The sentence is: *"Before you say this is done, name what else uses what you
changed, and say what no check covered."*

A to B changes only the script. B to C changes only the text.

**Grading.** A small program removes the script's report and the question
headings from the final message and keeps the final diff. Two graders who do
not know which way was used then compare each with the fault description
written beforehand. The owner decides where they disagree, and checks 20 others
picked at random. If graders can guess the way more often than chance, say so
with the result.

- **Keep the script** if B finds at least two more harmful changes than A.
- **Keep the questions** if C finds at least two more than B.
- For each, false alarms may rise by at most one case, and the median tokens
  used by at most 15%.

A change counts as found when two of its three runs find it. This is 144
sessions. Agree a spending limit first.

**This trial is small.** It can show a large effect and will miss a modest one.
It also tests taking over someone else's work, which is easier than judging
your own. If a half passes, use it for two weeks in the chosen projects and
count what it stopped, what it wrongly stopped and how often people went
around it. Then decide again.

A fourth way, with a separate reviewer answering the questions, would add 48
sessions. It has better support in published tests than self-checking.

After adoption, review the questions twice a year. Remove any that has not
changed the work. Fix or remove a check that is wrong more than one time in
ten.

## Open choices

1. **Build it?** The gaps come first. Then, recommended: build for the trial only.
2. **Where must unchecked work stop?** Recommended: where work joins `main`
   when agents share a local `main`, and at the push elsewhere. Closing a card
   runs no project command today. A Git `reference-transaction` hook can stop
   work there, including a fast-forward, which runs no other local hook. Git
   holds the lock on the branch meanwhile, so long checks do not belong inside
   it. Where they take minutes, use one landing command that checks the exact
   commit first and then moves `main` to it. Nothing local then stops someone who
   goes around that command, and `status` says that it cannot confirm it.
3. **How strong must a person's acceptance be?** Recommended: leave it as
   "waiting", with the person's words reported by the agent. Stronger proof
   needs a separate account for agents, or a hardware key that needs a touch,
   checked where an agent cannot change the checker.
4. **Test a separate reviewer too?** Recommended: yes, if the extra sessions
   fit the spending limit.
5. **Where should accepted losses live?** Recommended: each project names one
   existing place. No new ledger.
6. **How is a feature marked?** Recommended: a line in the commit message, as
   drafted. A branch name is lost once the work is merged, and a label on a card
   or pull request needs an outside service.
7. **Which projects?** The recommendation is in the private project map,
   because this repository is public.

## Later work this draft does not include

Building the package, catalog and evaluation entries, changes to
`implement-rfc`, fixes and setup in any project each need their own approval.
