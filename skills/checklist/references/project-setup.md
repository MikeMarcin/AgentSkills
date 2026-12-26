# Set up a project's checklist

The owner decides the questions. Draft them, show them, and save the file once
the owner agrees.

## Choose the questions

Write down what people on this project forget, as short questions with a yes or
no answer. For a multiplayer game:

```markdown
# Checklist

- Does it work on remote clients?
- Does it need migration?
- Does it need localization?
```

1. Ask the owner what they keep catching after a feature is called done. Then
   look through fixes, reverts and cards for things that were missed.
2. Keep each question to one line about one thing, in the project's own words.
   "Does it work offline?" is better than "Have all network conditions been
   considered?"
3. Ask about the product, not about good habits. "Is it well tested?" helps
   nobody.
4. Keep the list short enough to read in a minute. If some questions fit only
   one kind of work, group them under a heading such as "Games".
   Use the same questions for specs and features. Put the few that fit only one
   of them under "Specs only" or "Features only", such as "Did we try its
   riskiest requirement against the real code?"
5. If a command can answer a question, add it to the project's usual tests and
   leave the question out.

## Tell agents to use it

Add one line to the project's `AGENTS.md`, near its rules for finishing work:

```markdown
- Run the `checklist` skill before accepting a spec and before merging a feature.
```

Keep the questions out of `AGENTS.md`, so they have one home. Install the skill
in the project before adding the line.

## Keep it short

Add a question after a real failure it would have caught. Remove one that
always gets the same answer, or turn it into a check.
