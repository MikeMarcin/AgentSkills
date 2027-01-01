# Setting up a machine

Everything runs locally. Installing software, downloading models and granting
permissions are the owner's decisions, so say what you need and why first.

| Needed | macOS | Elsewhere |
|---|---|---|
| OBS Studio 30.2 or newer | `brew install --cask obs` | [obsproject.com](https://obsproject.com/download) |
| FFmpeg | `brew install ffmpeg` | package manager |
| whisper.cpp, with `whisper-cli` and `whisper-vad-speech-segments` on PATH | `brew install whisper.cpp` | [build it](https://github.com/ggml-org/whisper.cpp) |

Sessions and models live in `~/Movies/Playtests` on a Mac and
`~/Videos/Playtests` elsewhere. Set `PLAYTEST_HOME` to move them. Put two
files in its `models/` folder:

- [`ggml-large-v3-turbo.bin`](https://huggingface.co/ggerganov/whisper.cpp) (1.6 GB).
  Its SHA-1 should be `4af2b29d7ec73d781377bfd1758ca957a807e941`. Smaller models
  work but miss more names and mutters.
- [`ggml-silero-v6.2.0.bin`](https://huggingface.co/ggml-org/whisper-vad) (under
  1 MB). It finds speech. Without it Whisper invents sentences during silence.

## OBS

The owner opens OBS once and:

1. On a Mac, allows **Screen Recording** and **Microphone**. Camera and input
   monitoring aren't needed. macOS may ask to reopen OBS.
2. Turns on **Tools > WebSocket Server Settings > Enable WebSocket server**.
   The skill reads the port and password from OBS's own settings file. Never
   print them. `OBS_WEBSOCKET_PORT` and `OBS_WEBSOCKET_PASSWORD` override them.

The skill records in its own OBS profile and scene collection, both named
"Playtest feedback", and switches back to the owner's afterwards.

To use a microphone other than the system default, pass its OBS device ID as
`new --mic ID`.

## Platforms

Only macOS has been run for real. The Windows and Linux sources follow OBS's
documented inputs and are untested. There, run a short session first and
compare the tracks. On Linux, app sound is everything the computer plays. On
Wayland the desktop asks the tester to choose the window.

## When something is wrong

- **Blank picture** — The app is closed, hidden or on another display. Try
  `new --display 1`. An app with no bundle ID needs `--whole-display`.
- **OBS is open but not answering** — It is showing a question, or its
  WebSocket server is off.
- **OBS asks about safe mode** — It crashed last time. Choose the normal
  launch: safe mode turns off WebSockets. The skill avoids the question when
  it opens OBS itself. OBS removed `--disable-shutdown-check`.
- **Don't ask OBS 33 on a Mac for its application list** (the
  `GetInputPropertiesListPropertyItems` request). It crashes. `apps` asks macOS.

## Project settings

All optional, in `.mask/skill-config/playtest-feedback/`. Suggest additions
after a session, and change them only when asked.

`project.json`:

```json
{
  "terms": ["Emberwick", "Kestrel Bay"],
  "glossaries": ["docs/glossary.md"],
  "language": "en"
}
```

List the words a stranger would mishear. Glossary paths are relative to the
project, and a term is the start of a list item, table row or `term: meaning`
line. About 500 characters fit, `terms` first. `doctor` lists any that don't.
Use `"auto"` as the language for testers who switch languages.

`project.md`: how to launch the app, how to identify the running build and the
project's rules for cards.
