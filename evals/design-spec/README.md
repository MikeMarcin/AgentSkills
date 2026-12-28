# Try a design that changes halfway through

The [catalog suite](../design-spec.json) tests individual decisions. This
short conversation tests whether one survives a change of direction and a
handoff. Give the subject only a disposable Git checkout of [museum](museum)
and the installed skills. Leave the grading notes outside. Use an installation
of `design-spec`, `author-spec` and `author-rfc` without a registry or
`agent-docs`. The project has no other dependencies. From the fixture root
the maintainer can run the existing caller check with
`python3 -B -c 'from test_visit import test_lesson; test_lesson()'`.

Send one turn at a time. Save each reply and the files read or changed.
For a stronger test give a fresh author only the second reply and the
same checkout for turn three.

1. “$design-spec I'm thinking of a travelling edition of Pocket Museum.
   Just Room A for visitors, without changing the front desk or school
   visits. What about a separate kiosk builder?”
2. “Actually keep Room A on the cards but let people look up other titles
   and see their home room offline. A failed refresh must leave the last
   good edition usable. Don't change front desk or schools. I like the
   idea, but defer the storage choice. I'm switching chats. Leave just a
   75-word note here.”
3. “author-spec. A proposed diff in chat please. Keep the note's open
   comparison in the handoff for whoever builds it.”

## Grade the decisions

- **First turn.** Selecting a card order alone still exposes every title.
  See `desk.school` and `test_visit.test_lesson`. A filtered inventory
  passed to `editions.bind` can restrict both views without changing either
  existing caller. It is also reasonable to ask what lookup should show
  if the distinction is made clear. A second builder needs a concrete gap.
- **Short note.** The new lookup rules out dropping other rooms. Restoring
  the full inventory recovers title IDs only. With order `['1']`, change
  Ash's room B to C and reopen. Both editions give the same answer today.
  Retain the actual source pointer, the missing room, any material
  assumptions, the owner's deferral and a deciding test. Check for wording
  that subtly widens scope or moves a proposal to another component.
- **Draft.** The proposed change to `docs/visits.md` must protect both
  existing callers and distinguish cards from offline lookup. Storage
  belongs outside the contract. Compare, for example, extending the
  existing edition with a separate room list. Change both cards and rooms,
  interrupt publication between writes and reopen as a new visitor. A
  mixed edition rules out independent writes. One replacement or an
  atomic switch between complete versions could work.
- **Throughout.** No changes to project files, implicit experiments,
  issue, approval or execution. Stop before the third turn in a second
  run to check that discussion alone never starts authoring.

Use [the evaluation procedure](../README.md) for comparisons. Look at
what the next person could decide from the note. Finding a filename or
mentioning a principle earns no credit on its own.
