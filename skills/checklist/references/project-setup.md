# Set up a project's checklist

The owner decides the questions. Draft them, show them, and save the file once
the owner agrees.

## Choose the questions

1. Look for real failures in the project: fixes, reverts and cards that say
   something was missed. For each, write the question that would have caught it.
2. Keep about five to seven that apply to most features. Put a question that
   applies only to some work under a heading that says when, such as "When
   stored data changes".
3. Use the project's own names for its files, commands and limits. "Did the
   replay test in `tests/replay` run, and how many cases?" is better than "Are
   the tests good?"
4. If a command can answer a question, make it a check in the project's usual
   tests and leave the question out.

Use this as a starting point when the project has little history. Delete what
does not fit.

```markdown
# Checklist

Answer these before merging a feature.

1. What else reads, writes, copies or cleans up what this changes? How did you
   search?
2. What must still be true afterwards, and which check shows it?
3. Which checks ran on the finished work, how many tests ran, and what was
   skipped or not covered?
4. Did this remove or loosen a test, a limit or a rule that guarded something?
5. Could those checks pass while the feature is broken? Name any step that was
   simulated, and how the real one differs.
6. What got worse or stopped working, and who accepted it?

## When speed or memory matters

7. What did setup, first use, repeated use and peak memory cost before and
   after? Can anything now wait where it did not before?

## When stored data changes

8. If this stops halfway, what is left, and can it touch real user data?
```

## Tell agents to use it

Add one line to the project's `AGENTS.md`, near its rules for finishing work:

```markdown
- Before merging a feature, run the `checklist` skill.
```

Keep the questions out of `AGENTS.md`, so they have one home. Install the skill
in the project before adding the line.

## Keep it short

Add a question after a real failure it would have caught. Remove one that
always gets the same answer, or turn it into a check.
