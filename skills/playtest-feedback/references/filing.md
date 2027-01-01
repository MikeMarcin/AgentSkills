# Filing approved cards

1. Record the tester's choice. `approve SESSION --all-except card-3.md`, or
   `approve SESSION --card card-1.md card-2.md`. For all of them, give
   `--all-except` no names. It freezes a copy of each in
   `approved/`. Silence, a skipped question or a timeout is not approval.
2. File each path in `file_these` through the project's normal process. Where
   the project uses `implement-rfc`, follow **Individual filing** in its
   bookkeeping reference, one card at a time. Without a board, leave them.
3. After each one is confirmed, run `filed SESSION card-1.md CARD-0042`.

After an interruption, run `approve SESSION` again. It repeats nothing and
lists what remains. First check whether the board already has the card, since
it may have been moved or reworded. Retry with the same frozen file. Reword
only the draft: `check-notes` then shows the change as a correction.

Changing an existing card needs the same approval. If the project has no
supported way to do it, leave the addition as a proposal.

Finish by updating `readout.md` with what was filed and what is unresolved.
