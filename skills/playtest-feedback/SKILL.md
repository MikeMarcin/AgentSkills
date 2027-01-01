---
name: playtest-feedback
description: Record a person playing a game or using an app while they narrate, then turn what they said and did into timed notes, a short readout and draft cards. Also resumes a saved session or files its approved cards.
---

# Playtest feedback

The tester plays and talks. You are the producer taking notes: you run the
recording, work out what they meant and draft the follow-up. They should only
have to play, read a two-minute readout and say what to file. When an agent is
to play the game itself, use the project's own playtest skill.

Set `PT` to this skill's `scripts/playtest.py` and run it with Python 3.11+.
Commands print JSON. `status SESSION` names the next step at any point, so
**resume** a session by running it (`sessions` lists them). Nobody replays.

## Set up

1. Run `python3 "$PT" doctor --project ROOT`. It opens and records nothing.
   For anything missing, or the first use on a machine, read
   [setup](references/setup.md). Fix unreadable settings or glossaries now.
2. Read the `project_rules` file it names, if any, for how to launch, how to
   identify the build and how to write cards. Look at the project for what it
   doesn't say. If the app is already open, use it. Launch it only if it isn't.
   If you can't tell which app to record, ask.
3. Run `apps` for the app's ID and process, then
   `new --project ROOT --name NAME --app ID --build BUILD`. Identify the build
   from the running app, not just the checkout. If work on the app is split
   across branches, tell the tester what this build lacks. Omit `--build` if unsure.
   Use `--whole-display` only if the app can't be recorded alone, and say so.

## Get agreement, then record

Tell the tester, in a few lines:

- what is captured (app window, app sound, microphone, and on a Mac the menu bar)
- where it is saved, and that the recording stays on this machine
- that the transcript and selected pictures go to you, naming your provider
- to wear headphones, talk freely, and quit the app when done

Start only when they agree. Then:

1. `check SESSION` while they say a sentence and the app is making sound, not
   paused in a menu. Open its picture yourself. Fix
   any problem and check again. Use `record --accept-gap` only if the tester
   accepts that gap.
2. `record SESSION --pid PID`. They hear "Recording. Go ahead and play", and
   "Recording saved" at the end, since they are looking at the app and not at
   this chat. Tell them to expect both. A separate process watches the
   recording and warns them aloud if it fails.
3. `wait SESSION`, repeated if it returns `still_recording`. **Say nothing
   while they play**, even if you notice a bug. If OBS stops, tell them, and
   `record` again once they agree. It continues as the next recording.

Use `stop SESSION` if they ask to end without closing the app. If `status` says
a recording is `unwatched`, it continues without warnings: tell them, and stop
it when they're done.

## Review

1. `transcribe SESSION`. It runs locally and prints no transcript text.
2. Before you open the transcript or any picture, ask whether to leave any
   part out. Run `exclude SESSION 12:00 13:30` for each, widely if they are
   vague. If they refuse outside analysis, stop here and keep the files.
3. Ask them to jot down what they expect in the readout. Comparing it later
   shows what you missed.
4. Read [review](references/review.md) and follow it through to the readout.

## File

Draft every card locally. Agreeing to a playtest is not approval to file, and
neither is praise for a feature. After the readout, ask which cards to file:
in bulk ("all but 3") or one at a time through `attended-review`. For anything
approved, read [filing](references/filing.md). Unanswered cards stay drafts.
Filing a card doesn't authorize work on it.

Delete recordings only when asked. `status` gives their location and size.
