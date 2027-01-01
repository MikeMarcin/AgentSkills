# Playtest feedback

A tester plays a game or uses an app while talking. The agent records the
session, works out what the tester meant and turns it into notes and cards.
The tester's effort goes into playing. The agent does the follow-up.

This covers one tester who asked for the session and speaks for themselves.
The tester may be the project's owner.

## Start

- The agent uses the app the tester already has open, or launches it the
  way the project describes. If neither settles what to record, it asks.
- Before recording, the agent says what will be captured (which window or
  display, microphone, app sound), where it will be saved and what will
  be sent off the machine for analysis, and to whom. If only a whole display
  can be recorded, it says so. Recording starts when the tester agrees.
  Sending anything more later needs a new agreement.
- A short check confirms that picture and voice reach the file, and app
  sound if the tester wants it. The session waits until they do or the tester
  accepts the gap.
- Recording uses OBS Studio on every platform. Voice and app sound are
  kept on separate tracks of one recording, so nothing needs syncing.
- The session records which build was played. If that can't be
  established, notes and cards say the build is unknown.

## Play

- The agent stays quiet while the tester plays. The one exception is a
  recording failure.
- During play, the agent checks that the recording is still growing, still
  shows the app and still has a working microphone. If not, it tells the
  tester within a minute, in a way they will notice while playing.
  A tester who is simply quiet doesn't set this off.
- Stopping the session or quitting the app ends the recording cleanly. If the
  app or recorder crashes, at most the last minute is lost.
- The notes state the time of any crash and any part of the session that
  is missing.

## Transcript

- The transcript covers the whole recording. Any stretch that couldn't be
  transcribed is listed with its times.
- Every passage has a time that leads to the same moment in the recording.
- The transcript as first produced is kept. Corrections, such as a
  misheard game term, are shown as corrections.
- Words the agent isn't sure of are marked. A card that depends on them
  says so.
- App dialogue is never quoted as the tester's words. If the speaker is
  unclear, the passage is marked.

## Notes

- The agent goes through the whole session before drafting any card.
  A later remark can answer, change or withdraw an earlier one.
- Every distinct piece of feedback becomes a timed note, with what
  happened to it: a card, an addition, a question, something to protect
  or no action and why.
- Each note says whether the tester said it, the recording shows it or the
  agent inferred it.
- A problem and the tester's suggested fix are recorded separately. The
  suggestion is kept in the tester's words and is not a requirement.
- Trouble the recording shows counts even if the tester said nothing,
  such as failing the same jump four times. The notes say which
  stretches of picture were not reviewed.
- Things the tester liked are noted as worth protecting. Praise
  doesn't accept, approve or close any existing work.
- Notes describe one person's session. They make no claim about players
  in general.

## Cards

- Each card covers one problem. It has the build, session and time, the
  tester's words or what the recording shows, and a check someone can do.
- A card makes sense to a reader who has no access to the recording. It
  contains no path on the tester's machine.
- The agent checks the project's current cards first. For a problem already
  covered, it proposes an addition to that card. A conflict with an earlier
  decision becomes a question for the tester.
- Every card is first drafted on the tester's machine, whether or not the
  project has a board or it is available.
- Nothing is filed until the tester approves it, either in bulk ("file all but
  3") or card by card in an attended review. Agreeing to a playtest isn't
  approval. A card without an answer stays a draft.
- Approved cards are filed through the project's normal process. Changing an
  existing card needs the same approval. Without a supported way to change
  a card, the addition stays a proposal.
- Filing a card doesn't authorize work on it.

## Readout

The session ends with a summary the tester can read in about two minutes.
It covers the main findings, proposed cards and additions, questions only the
tester can answer, things to protect and any gaps in what was heard or seen.
It links to the full notes. After filing, it is updated with what was actually
filed and anything unresolved.

If review isn't finished, the readout says so. An unfinished review is
never presented as a session with nothing to report.

## Picking a session back up

- A saved session can be resumed without playing again. The recording, build,
  completed work, corrections and known gaps are kept, and only unfinished
  work is done.
- Going through a session again can improve a draft that hasn't been submitted
  for filing. Once filing starts, that draft stays as submitted until the
  outcome is known. Later changes are shown as separate corrections.
- A problem already filed from a session is not filed again, even if its card
  has since moved or been reworded.

## Project settings

- Settings live in the project under `.mask/skill-config/playtest-feedback/`. They can
  supply unusual terms, glossary files, how to launch, how to identify
  the build and rules for writing cards.
- The skill itself contains no project's names, terms or launch steps.
- Every setting is optional and works without the others. An unreadable
  settings file or missing glossary is reported before recording.
- Terms and glossaries improve the transcript and the wording of cards. If
  some terms couldn't be used, the agent says which.
- The agent may suggest a new term. It changes settings only when asked.

## Privacy and storage

- Recordings stay on the tester's machine unless the tester asks to send
  one somewhere.
- Before anything is sent for analysis, the tester can name parts of the
  session to leave out. Those parts are not sent.
- If the tester doesn't agree to outside analysis, the recording and
  any transcript made on the machine are kept, and the agent stops there.
- Recordings, transcripts and stills are saved outside the project's
  checkout. The readout gives their location and size. The agent deletes
  them only when asked.
- Other people's voices and unrelated private content on screen are left
  out of notes and cards.
