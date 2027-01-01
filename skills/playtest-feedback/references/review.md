# From transcript to readout

Go through the whole session before drafting any card. A later remark often
answers, changes or withdraws an earlier one: "Is this broken?" followed by
"Oh, it's only in combat. It should say that" is one problem, and it isn't
that the thing is broken.

## Read and look

1. Read all of `transcript.md`. Fix misheard names with
   `correct SESSION v12 "the right words"`, which keeps the original. Correct
   only what the context makes clear. Never complete a sentence for them.
   Lines marked `gap` with "possibly" are guesses at quiet sounds. Some are real
   remarks and some are invented from music. Check the picture at that time, and
   ask the tester before treating one as theirs.
2. Look at the picture for the whole session: `stills SESSION --every 10` makes
   sheets of nine with their times. Go closer with
   `--start 4:00 --end 5:00 --every 2` around each remark that points at
   something ("this", "over there"), around marked gaps, and wherever the same
   scene keeps coming back. **Quiet stretches matter most**: a tester who fails
   a jump four times may say nothing. `--at 4:12` gives one full-size picture.
3. Times in a session's second recording are written `2/3:12`.

## Write notes.json

Save it in the session folder. Every tester passage must be in a note or in
`not_feedback`, which is for small talk and reading text aloud.

```json
{
  "notes": [
    {
      "id": "n1",
      "at": "3:12",
      "passages": ["v14", "v17-v18"],
      "basis": "said",
      "text": "Nothing shows that the shrine only works in combat.",
      "quote": "It should say that.",
      "suggestion": "Maybe make it glow.",
      "outcome": "card",
      "card": "cards/shrine-combat-only.md"
    }
  ],
  "not_feedback": ["v1-v3"],
  "picture": [{"from": "0:00", "to": "31:40", "every": 10}]
}
```

- `basis`: **said** by the tester, **seen** in the recording, **inferred** by you
  or **answered** by them afterwards. Something they only showed is never "said".
- `quote` and `suggestion`: their exact words from the cited passages. A
  suggestion is an idea, not a requirement. Keep it apart from the problem.
- `outcome`:
  - `card` — one problem, with its draft in `card`
  - `addition` — an existing card in `target` already covers it
  - `question` — only the tester can settle it, including any conflict with
    an earlier decision
  - `protect` — they liked it. This accepts or closes nothing.
  - `none` — with `why`
- `picture`: what you really looked at. Anything else is reported as unreviewed.
- Passages marked as possibly the app's voice aren't the tester's words.

Notes describe one person's session. Don't write "players".

## Draft cards

First search the project's open and finished cards and its recorded decisions.
Then write one draft per problem in the session's `cards/` folder. If the
`author-issue` skill is available, use its `draft.py`. Otherwise write a title,
scope and check in Markdown.

A developer without the recording should be able to act on it. Include the
build, session name and time, the tester's words or what was seen, and a check
someone can perform. Leave out file paths on this machine, other people's
voices and private things on screen. If the words behind it were unsure, say
what was unclear.

## Check, then write the readout

Run `check-notes SESSION` until `complete` is true. It catches missed
passages, invented quotes, missing drafts and private paths, and writes
`notes.md` with the recording's gaps. It can't judge whether you understood
them. Before relying on it, reread each note against the remarks around it.

Write `readout.md` in the session folder and give it in your reply. It should
take about two minutes to read:

1. the main findings, most important first
2. proposed cards, numbered, and proposed additions
3. questions only they can answer
4. what to protect
5. what wasn't heard or seen, including anything `check-notes` listed
6. links to `notes.md`, the recording and its size

If the review isn't finished, say so at the top. Then compare it with what
they expected: kept, wrong, duplicate and missed. Record that and the time
it took to correct in the session's `trial.md`.
