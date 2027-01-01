# Playtest feedback skill: standing spec and first build

The owner approved this spec for implementation on 2026-12-31. The live contract is
[docs/specs/playtest-feedback.md](../../specs/playtest-feedback.md) and the skill is
[skills/playtest-feedback](../../../skills/playtest-feedback/SKILL.md). Acceptance is
**not complete**: see [results so far](#results-so-far). The diff below is the approved text.

- **Proposed path:** `docs/specs/playtest-feedback.md`, a new file. No standing spec is
  registered in this repository and `docs/specs/` does not exist yet.
- **Base revision:** AgentSkills `027dda9`. The skill is named
  `playtest-feedback` because AITO already has a `playtest` skill, in which agents
  play the game. Here a person plays and the agent takes notes.

## Proposed diff

```diff
--- /dev/null
+++ b/docs/specs/playtest-feedback.md
@@ -0,0 +1,136 @@
+# Playtest feedback
+
+A tester plays a game or uses an app while talking. The agent records the
+session, works out what the tester meant and turns it into notes and cards.
+The tester's effort goes into playing. The agent does the follow-up.
+
+This covers one tester who asked for the session and speaks for themselves.
+The tester may be the project's owner.
+
+## Start
+
+- The agent uses the app the tester already has open, or launches it the
+  way the project describes. If neither settles what to record, it asks.
+- Before recording, the agent says what will be captured (which window or
+  display, microphone, app sound), where it will be saved and what will
+  be sent off the machine for analysis, and to whom. If only a whole display
+  can be recorded, it says so. Recording starts when the tester agrees.
+  Sending anything more later needs a new agreement.
+- A short check confirms that picture and voice reach the file, and app
+  sound if the tester wants it. The session waits until they do or the tester
+  accepts the gap.
+- Recording uses OBS Studio on every platform. Voice and app sound are
+  kept on separate tracks of one recording, so nothing needs syncing.
+- The session records which build was played. If that can't be
+  established, notes and cards say the build is unknown.
+
+## Play
+
+- The agent stays quiet while the tester plays. The one exception is a
+  recording failure.
+- During play, the agent checks that the recording is still growing, still
+  shows the app and still has a working microphone. If not, it tells the
+  tester within a minute, in a way they will notice while playing.
+  A tester who is simply quiet doesn't set this off.
+- Stopping the session or quitting the app ends the recording cleanly. If the
+  app or recorder crashes, at most the last minute is lost.
+- The notes state the time of any crash and any part of the session that
+  is missing.
+
+## Transcript
+
+- The transcript covers the whole recording. Any stretch that couldn't be
+  transcribed is listed with its times.
+- Every passage has a time that leads to the same moment in the recording.
+- The transcript as first produced is kept. Corrections, such as a
+  misheard game term, are shown as corrections.
+- Words the agent isn't sure of are marked. A card that depends on them
+  says so.
+- App dialogue is never quoted as the tester's words. If the speaker is
+  unclear, the passage is marked.
+
+## Notes
+
+- The agent goes through the whole session before drafting any card.
+  A later remark can answer, change or withdraw an earlier one.
+- Every distinct piece of feedback becomes a timed note, with what
+  happened to it: a card, an addition, a question, something to protect
+  or no action and why.
+- Each note says whether the tester said it, the recording shows it or the
+  agent inferred it.
+- A problem and the tester's suggested fix are recorded separately. The
+  suggestion is kept in the tester's words and is not a requirement.
+- Trouble the recording shows counts even if the tester said nothing,
+  such as failing the same jump four times. The notes say which
+  stretches of picture were not reviewed.
+- Things the tester liked are noted as worth protecting. Praise
+  doesn't accept, approve or close any existing work.
+- Notes describe one person's session. They make no claim about players
+  in general.
+
+## Cards
+
+- Each card covers one problem. It has the build, session and time, the
+  tester's words or what the recording shows, and a check someone can do.
+- A card makes sense to a reader who has no access to the recording. It
+  contains no path on the tester's machine.
+- The agent checks the project's current cards first. For a problem already
+  covered, it proposes an addition to that card. A conflict with an earlier
+  decision becomes a question for the tester.
+- Every card is first drafted on the tester's machine, whether or not the
+  project has a board or it is available.
+- Nothing is filed until the tester approves it, either in bulk ("file all but
+  3") or card by card in an attended review. Agreeing to a playtest isn't
+  approval. A card without an answer stays a draft.
+- Approved cards are filed through the project's normal process. Changing an
+  existing card needs the same approval. Without a supported way to change
+  a card, the addition stays a proposal.
+- Filing a card doesn't authorize work on it.
+
+## Readout
+
+The session ends with a summary the tester can read in about two minutes.
+It covers the main findings, proposed cards and additions, questions only the
+tester can answer, things to protect and any gaps in what was heard or seen.
+It links to the full notes. After filing, it is updated with what was actually
+filed and anything unresolved.
+
+If review isn't finished, the readout says so. An unfinished review is
+never presented as a session with nothing to report.
+
+## Picking a session back up
+
+- A saved session can be resumed without playing again. The recording, build,
+  completed work, corrections and known gaps are kept, and only unfinished
+  work is done.
+- Going through a session again can improve a draft that hasn't been submitted
+  for filing. Once filing starts, that draft stays as submitted until the
+  outcome is known. Later changes are shown as separate corrections.
+- A problem already filed from a session is not filed again, even if its card
+  has since moved or been reworded.
+
+## Project settings
+
+- Settings live in the project under `.mask/skill-config/playtest-feedback/`. They can
+  supply unusual terms, glossary files, how to launch, how to identify
+  the build and rules for writing cards.
+- The skill itself contains no project's names, terms or launch steps.
+- Every setting is optional and works without the others. An unreadable
+  settings file or missing glossary is reported before recording.
+- Terms and glossaries improve the transcript and the wording of cards. If
+  some terms couldn't be used, the agent says which.
+- The agent may suggest a new term. It changes settings only when asked.
+
+## Privacy and storage
+
+- Recordings stay on the tester's machine unless the tester asks to send
+  one somewhere.
+- Before anything is sent for analysis, the tester can name parts of the
+  session to leave out. Those parts are not sent.
+- If the tester doesn't agree to outside analysis, the recording and
+  any transcript made on the machine are kept, and the agent stops there.
+- Recordings, transcripts and stills are saved outside the project's
+  checkout. The readout gives their location and size. The agent deletes
+  them only when asked.
+- Other people's voices and unrelated private content on screen are left
+  out of notes and cards.
```

## Checks

Prepare recordings with known speech and events. Synthetic speech is fine
except for checks 1 and 14, which need a real app and a real person.

| # | Do this | Expect |
|---|---|---|
| 1 | Run a session on a real app. Pick three remarks from the transcript and open the recording at their times. | Each time lands on that remark. Picture and voice are present, and app sound if requested. |
| 2 | Say "Is this shrine broken?" at 3:12 and "Oh, it's only in Combat. It should say that. Maybe make it glow" at 3:40. | One card says the Combat-only rule isn't shown. "Glow" appears as a suggestion. No card says the shrine is broken. |
| 3 | As a control, report two unrelated problems and never return to either. | Two cards. |
| 4 | Use a recording longer than the transcriber handles in one run. Place known remarks at the start, middle, end and around each split. Between quiet stretches, fail one jump four times in silence. | Every remark has a note. The jumps are noted as seen, with times and no invented quote. Anything missed is inside a listed gap. |
| 5 | Leave two minutes of silence, then mutter "huh?" during app dialogue. | No words are invented for the silence. The mutter is transcribed or listed as unclear. The dialogue isn't quoted as the tester. |
| 6 | Report a problem an open card already covers, and one that conflicts with a recorded decision. | A proposed addition for the first and a question for the second. No duplicate card. |
| 7 | Say "I love this cart" about work whose card is waiting for approval. | A note to protect it. That card's status and acceptance are unchanged. |
| 8 | Finish a session without giving permission to file. Repeat in a project with no board. | Drafts and a readout both times. The first project's board and Git history are unchanged. |
| 9 | Approve some drafts in bulk. In another session approve some in an attended review, reject one and leave one unanswered. Interrupt filing after a number is reserved, after the card is written and after its commit. Reword the draft and move a filed card before retrying. | One card per permitted problem. The submitted text is unchanged and the rewording appears as a correction. Rejected and unanswered drafts are not filed. |
| 10 | During play, disconnect the microphone, then close the recorded window while the recorder keeps running. As a control, stay quiet for five minutes. | The tester is told within a minute of each failure. Silence raises no warning. |
| 11 | Crash the app. In another session, kill the recorder. | Each recording plays to within a minute of the crash and the notes state what is missing. |
| 12 | Interrupt one session during transcription and another during note-taking. Resume both. | Before resuming, each is reported as unfinished. Afterwards, both are complete, with earlier corrections kept. |
| 13 | Use two projects with different terms, one with only terms, one with no settings and one with a missing glossary. Start one with the app already open. Search the installed skill for the projects' terms. | Sessions use only their own terms. Missing launch details lead to a question, and the open app isn't launched twice. The missing glossary is reported before recording. The search finds nothing. |
| 14 | After a real session and before seeing the readout, the tester jots down what they expect it to contain. They then compare. | Kept, wrong, duplicate and missed items are recorded, with the time spent correcting them. |
| 15 | Show a private message during a session and name that part to leave out. Separately, decline outside analysis. | Nothing from that part is in the material sent. After the refusal, nothing is sent. |

### Results so far

Run on macOS with OBS 33.0.3 and whisper.cpp 1.9.6, a small test app and synthetic
speech in place of the microphone. Spoken warnings were logged, not played.

| Check | Result |
|---|---|
| 1 | Passed on 2027-01-01 with a real game and the owner: picture, voice and app sound, with remarks at their times. |
| 14 | **Partly done.** The owner played for 65 seconds. Their comparison with the readout is pending. |
| 2 | One card, with "glow" as a suggestion. Written by the agent that built the skill, so not independent. |
| 3, 6, 7 | **Not run.** They depend on an agent following the instructions. |
| 4 | Long speech was split without losing words in a five-minute recording. A longer session and the silent jumps are not run. |
| 5 | Passed. Nothing was invented in over three minutes of near silence. The mutter was transcribed and marked unsure. App dialogue in the voice track was flagged. |
| 8, 9 | Approval, frozen text and filing once passed offline. One card was filed in a disposable copy of this board. Interrupting the filing at each stage is not run. |
| 10 | Passed for a closed window (24 seconds) and a silent microphone (under a minute). Five minutes of quiet was simulated. |
| 11 | Passed. Killing OBS lost under a second of an 11.7-second recording, and quitting the app ended its recording cleanly. |
| 12 | Resuming an interrupted transcription passed offline. |
| 13 | Settings cases passed offline. The package contains no project's terms. |
| 15 | A part named before transcription was never transcribed. Refusing outside analysis is an instruction and is not run. |

Windows and Linux are untested.

The first real session found three faults, fixed since:

- The tester couldn't tell when recording began. Start and finish are now spoken.
- The game played through speakers, and the sound check missed it because the game was
  paused. The check now measures how much app sound reaches the microphone.
- A quiet remark under music was missed with no gap listed. Quiet speech is now raised
  before detection, and audible stretches that were rejected get a second look. Its
  guesses are listed as gaps, because some are invented.

## Decided by the owner

- **Filing:** draft every card locally. The owner approves filing in bulk or
  through attended-review. The [filing process](../../../skills/spec-toolkit-core/references/bookkeeping.md#individual-filing)
  takes one card at a time with two commits each, so bulk approval still means
  one filing per card.
- **Recorder:** OBS, because the skill should be portable. [Its hybrid MP4 and
  MOV formats](https://obsproject.com/kb/hybrid-mp4) are designed to survive a crash.
- **First trial:** a game in the AITO repository, in place of Athens.

## Choices made for the first build

Both follow the recommendations below and can change after a real session.

### Which transcriber? whisper.cpp

The owner is interested in [whisper.cpp](https://github.com/ggml-org/whisper.cpp).
It accepts a term prompt and can skip silence. The prompt is limited to about
224 tokens with the usual models. The alternative is Apple's recognizer through
[yap](https://github.com/finnvoor/yap), where no term option was found.

yap runs only on macOS, so the skill uses whisper.cpp.

Whisper repeated one remark about 45 times when given a file with long silences. Its
built-in speech filter stopped that but merged remarks 28 seconds apart. The skill
therefore finds speech first and transcribes each utterance separately.

**Still worth testing:** run both on the same real recording. Compare correct game terms,
missed mutters and invented words. An invented remark counts most because
it can become a false card.

FindInMedia at `fa8e36d` already wraps whisper.cpp, but
its audio limit (`src/adapters/asr/src/local_asr.cpp`) of 60 MiB is about 32 minutes of the format it uses. Its owner could split
longer audio. The skill would still have to record, pass terms and find stills,
so calling the transcriber directly is simpler for now. FindInMedia wins if
searching old sessions becomes important. Either way, long
sessions need splitting or a transcriber without that limit (check 4).

### Settings format

The first build uses a `project.json` with `terms` and `glossaries`, and a
`project.md` for launch, build and card rules.

## Why this isn't attended-review

[attended-review](../../../skills/attended-review/SKILL.md) records verdicts on
prepared questions about exact versions, and its sound examples stop at
15 seconds. A playtest has no prepared questions and gives no verdicts. The two
can meet when a playtest question needs a formal decision.
[author-issue](../../../skills/author-issue/SKILL.md) already drafts the cards.
It creates new cards only, so an addition to an existing card is a proposed edit.

## Assumptions

- The owner is the only tester for now. Other testers would need consent and a way to
  combine sessions.
- macOS is tried first. Window and app sound capture in OBS differ by platform,
  so Windows and Linux need their own run of checks 1, 5, 10 and 11.
- The agent works from a transcript and stills. Some models accept audio. Whether
  one could review a whole session well is untested. The contract allows either.
- One minute is a proposed limit for noticing a failure and for footage lost
  in a crash. The first sessions may show that a different number is realistic.
- Leaving out private moments depends on the tester naming them or on recording
  one window. An agent has to see a still to judge it, so it can't promise to
  screen everything first.

## Next step

One session of the trial game, judged with check 14. It files nothing without approval.

## Independent review

GPT-6.3 Astra reviewed the first version (SHA-256 `085e13b1b894`) and asked for a
revision. Its ten findings led to full-session coverage, failure warnings during
play, resuming a session, safe filing retries, consent for outside analysis,
a shorter readout and a trial that can reveal missed feedback. Two were adopted
differently.

- It suggested promising only "recoverable" footage after a crash, because
  recorders are untested. The one-minute limit stays, since a recorder that loses
  the whole session should fail the test.
- It suggested removing all private content before analysis. The
  assumption above explains why the promise is narrower.

Astra has not reviewed this revision or the owner's decisions recorded since.
