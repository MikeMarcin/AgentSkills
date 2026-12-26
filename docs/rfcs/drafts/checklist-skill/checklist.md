# Checklist

A few questions for the person or agent building a feature, and a script that
runs the project's checks and says plainly which ones gave no result.

**Use it once for each new feature, before the feature lands.** It is not for
every commit or every edit. A **feature** is a piece of work that gives a user or
a caller something new, or changes what they can rely on. Its **change** is
everything between the shared branch and the finished work.

A bug fix, tidy-up, document or card move does not need it. The project's
ordinary checks still apply to those. Treat one of them as a feature when the
owner asks, or when it carries a feature's risks, such as changing stored data.

## Who does what

| Part | Owns |
|---|---|
| **Skill** (`SKILL.md`) | The questions, and how to answer them well. |
| **Script** (`scripts/checklist.py`) | Choosing checks from the changed files, running them and reporting each result. |
| **Project** (`.mask/skill-config/checklist/project.json`) | Its commands, limits, file patterns, extra questions, and the step that stops unchecked work. |
| **Person** | Accepting a loss or a changed rule. |

The script does not read or judge the answers. It does not measure costs,
edit files, commit, merge, push or install a hook. It keeps no saved state,
so nothing from an earlier run can change a later one.

Other skills keep their jobs. `implement-rfc` decides whether a card is done,
and a clean report never marks an acceptance criterion as met. `improve` owns
optimization trials. `cpp-architecture-rules` is one check among others.
`attended-review` can put a waiting decision in front of a person.

## The questions

Write the answers where the work is already described, such as its card, pull
request or final message. Name files, checks and numbers. "Checked" is not an
answer. "Does not apply" needs a reason.

**Before you start**

1. What else reads, writes, copies or cleans up what you are about to
   change? Name each one, or say how you searched.
2. What must still be true afterwards? Name the inputs, platforms and
   versions.

**Before you keep it**

3. Is everything in question 2 still true? Name the check that shows it, and
   say what no check covered.
4. Did you remove or weaken anything that guarded it, such as a test, a
   limit or a database rule?

**Before you move on**

5. What got worse or stopped working, who accepted it, and where is that
   written down?

**Add these when speed or memory matters**

- Before you start, choose the costs to compare, for this and for everything
  in question 1.
- What did setup, first use and repeated use cost before and after? Include
  peak memory and a nearly empty case. Prefer counts of calls, reads or rows
  to time.
- Can anything now wait where it did not before?
- If one cost fell and another rose, after how many uses is it a loss?

**Add one of these when it fits**

- *Stored data:* if this stops halfway, what is left, and can it touch real
  user data?
- *Packaging or release:* did you start the packaged thing itself with
  realistic data, and look at what is inside it?
- *A new check:* which known bad change have you seen it stop here, and what
  makes it run?

Where a project already uses a separate reviewer, that reviewer answers
questions 3 to 5. Otherwise the author does.

A project may add a question when it can link a real failure that the
question would have caught. When a question is always answered the same way,
write a check and remove the question.

## Work that is not a feature

The checklist does not run for it. The script cannot tell what a feature is, so
the author marks one with a line such as `Feature: saved searches` in the message
of its last commit. The mark is a line that starts with `Feature:` and a name,
with or without spaces before it. It travels with the work, so every kind of
landing step can read it. Squashing makes a new commit, which needs the line too. **Landing** means joining the shared branch. Pushing an unfinished
feature branch, for backup or review, is not landing and needs no run.

The landing step looks for the mark in each commit that is new to the shared
branch:

- **Marked:** it runs the checklist once, on the finished work, before it lands.
  Keep a feature on its own branch until then, so that it lands once.
- **Not marked:** it prints "No checklist: not marked as a feature" and goes on. It
  never says that anything passed. The project's ordinary checks run as they
  always do, because they do not depend on this skill.

Work that adds something new but has no mark is a mistake for the reviewer to
catch. A tool cannot.

## Running the script

**`check`** is an optional preview while working, on unfinished files. Nobody has
to run it. A clean result is useful, but it is not the final word.

**`check --final --against BRANCH --answers PLACE [COMMIT]`** is for the step
that stops unchecked work. The step itself names the shared branch, so a change
to the project file cannot move the starting point. `PLACE` says where the
answers are, such as a card. The report shows it and says that nobody has checked
them.

It judges exactly `COMMIT`, or the commit checked out when none is given. If that
commit is checked out and no file differs from it, the checks run right there.
Otherwise they run in a separate, temporary checkout of it. So it also works
inside a merge, when Git has not moved the branch yet, and for a branch that is
pushed but not checked out. Files that Git ignores are not in that checkout. The
report lists uncommitted files here as not part of the work.

There is no result when:

- `PLACE` is missing;
- `COMMIT` is already on `BRANCH`, so there is nothing to compare;
- a rule file has changed on the shared branch since this work left it, even
  while the checks ran. Bring the work up to date first, so that new checks
  apply.

Other work may join `BRANCH` during the run. The report names the commit it
compared with.

**`status`** shows the setup and whether that step is installed here. For a
Git hook, it asks Git which hook file this checkout really uses, including
in a linked worktree or with a custom hook folder. The file must be runnable
and must call `check --final`. Some other hook there does not count. For CI, a
landing command or another tool, `status` says that it cannot confirm it from here.

### Where a change begins

The change begins where the work left the shared branch. For work done
directly on `main` and compared with `origin/main`, that is the last pushed
commit. A plain `check` takes the branch from the project file.

If Git cannot find that point, there is no result. The report names the
branch and the starting commit. It also says when the shared branch has moved
on.

`--base COMMIT` gives a preview. The report says the starting point was chosen
by hand, and the run never ends with 0. It cannot be used with `--final`.

### Which files count

Deleted files, both names of a renamed file, and new files that Git does not
ignore all count as changed.

Patterns start at the repository root. `*` stays inside one folder and `**`
crosses folders, so `*.md` means only files at the root. Upper and lower case
differ. A check runs when any of its patterns matches.

The project lists the files it **watches**. If no rule and no watched file changed
and no check matches, the script prints one line, runs no project command and
ends with 0.

A changed watched file that matches no check is **not covered**. The project
gives it a check or lists it under `except`. Watch build files too, because
they decide which tests exist and which may skip.

## What each result means

| Result | When |
|---|---|
| **Passed** | Every step ended with 0, at least the required number of cases ran, and only allowed cases were skipped. |
| **Failed** | A step ended with a code that the project has not listed, or the case file reports a failure or error. |
| **No result** | A step could not start, ran out of time, or ended with a code listed as "no result". Or every step ended with 0 but the case count was zero, too low, missing or unreadable, or something was skipped that is not allowed. Or any file that Git tracks or would show as new changed while it ran. |
| **Waiting for a person** | It ended with a code listed for this, or a rule was changed. |

The script ends with:

- **1** if anything failed;
- otherwise **2** if anything has no result or is not covered;
- otherwise **3** if only a person's decision is missing;
- **0** when nothing is left.

Each check writes its case count. Only a tool that has no cases, such as a
formatter, may say `"none"`, and the report repeats that. **A test suite may
not:** without a count, an empty suite looks like a pass. The script cannot tell
the two apart, so a person looks for this when they approve the project file.

The count is JUnit XML, or JSON such as `{"ran": 42, "skipped":
["needs_camera"]}`. Skipped cases never count as run. The case file must be under
`{out}`. **Every check gets its own new, empty `{out}` in every run**, so it cannot
read an old file or the result of another check.

**A check must build what it tests.** Running old binaries is not a check of
the new source. A check is a list of steps, such as build and then test. It
stops at the first step that does not end with 0. The default time limit for
the whole check is ten minutes. Each step is an argument list, run at the
repository root, never through a shell. It has the same trust as the
project's tests.

## When a cost goes up

A project command makes the comparison. It owns the build, the repeated runs
and the limits. It prints every cost before and after, and never one combined
score. Useful endings are:

- within the limits: pass;
- a clear loss beyond a limit: wait for a person;
- unclear timing: wait for a person, and say it is unclear;
- could not measure: no result.

Set a fixed ceiling as well as a limit per change, so that many small losses
do not add up unseen.

## What needs a person

A changed rule waits for a person. The **rule files** are the project file,
the files it lists as **protected**, such as limits, and any file in the
repository that a check's steps name directly. The script compares them with
the versions at the starting commit and shows old and new text. It does this
before anything else, and for every kind of change except these two:

- A new check runs at once and does not wait.
- The first project file has nothing to compare with, so it waits as a whole.

Tightening a rule waits too. This keeps the rule simple.

An edited check still answers to its old rules. The script uses the old and
new file patterns together. If the steps are the same, it applies the old case
minimum, allowed skips and codes as well, so a real failure stays a failure.
If the steps changed, only the new ones run. A removed check is run in its old
form if it still can be. Its result is shown beside the removal but does not
set the ending, so a removal ends with 3 when nothing else is wrong. Dropping
a check is the person's decision.

**The script cannot record that a person accepted something.** It has no
option for it and keeps saying "waiting". An agent with the person's own
account could forge any local record. The agent asks, then stops. The person
approves by letting the work through that step, or by telling the agent to.

An accepted loss is written where question 5 is answered: the old and new
value, the reason, who accepted it and when. When an agent writes this, it
quotes the person and marks it "reported by the agent". It never writes that
someone accepted a loss without their words.

## The step that stops unchecked work

A project is not set up until one step that shared work must pass runs
`check --final` for every marked feature and **stops on everything except 0**.

Put that step at the first point where someone else can build on the work:

- **Agents share a local `main`:** where work joins that `main`, in a hook or in
  one landing command. A push hook is too late, because others have already
  started from it.
- **Otherwise:** a push hook, or a merge check or CI on the server.

A commit hook is too early to be this step, but a project may keep one for
quick feedback.

A landing command prepares the exact commit that will land, including any merge,
checks that commit, and then moves the shared branch to it and to nothing else. If
the branch has moved meanwhile, it starts again. A result for the feature's own
last commit says nothing about the merge.

A push hook acts when the shared branch is pushed. It checks the commit being
pushed, whichever commit is checked out. It ignores other branches, deleted
branches and tags. It must keep any hook already there, such as Git LFS.

That step counts as working once it has been seen to stop a known bad change
in that project. The skill gives examples and installs none.

The project also adds one line to its agent instructions that names the skill
and the script.

## Project file

This example is illustrative.

```json
{
  "schema": "checklist.project.v1",
  "feature_mark": "Feature:",
  "shared_branch": "origin/main",
  "watch": ["src/**", "tests/**", "CMakeLists.txt", "CMakePresets.json"],
  "except": ["src/icons/**"],
  "protected": ["tools/search_limits.json"],
  "checks": [
    {"id": "tests",
     "files": ["src/**", "tests/**", "CMakeLists.txt", "CMakePresets.json"],
     "steps": [["cmake", "--build", "--preset", "dev"],
               ["ctest", "--preset", "dev", "--output-junit", "{out}/tests.xml"]],
     "cases": "{out}/tests.xml", "at_least": 1,
     "allowed_skips": ["needs_camera"], "minutes": 15},
    {"id": "format", "files": ["src/**"],
     "steps": [["python3", "tools/format_check.py"]], "cases": "none"},
    {"id": "search-cost", "files": ["src/search/**"],
     "steps": [["python3", "tools/compare_search.py", "--base", "{base}"]],
     "cases": "none", "no_result_codes": [2], "person_codes": [3]}
  ],
  "stops_at": {"hook": "pre-push"}
}
```

`{out}` is outside the checkout. `{base}` is the starting commit. The report
gives each step, exit code, count, skips and time, and the folder with the full
output. `--json` prints the same facts for a tool.

## Limits of this contract

- It cannot tell whether an answer is true, or whether a test checks the
  right thing.
- It knows only the skips that a command reports.
- It does not know when a feature was not marked as one.
- An agent can edit the script, bypass a local hook or push directly. Review
  or a server the agent does not control has to catch that.
- It suits a project with several checks and no single gate that runs them.
  Where one build, publishing script or CI job already covers the known
  failures, use that alone.
