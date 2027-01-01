"""Record, transcribe and review one narrated playtest. See SKILL.md."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import capture
from capture import save
from obs import Obs, ObsError, server_settings
import transcript

CONFIG = ".mask/skill-config/playtest-feedback"
SETTINGS = {"terms": list, "glossaries": list, "language": str}
OUTCOMES = ("card", "addition", "question", "protect", "none")
BASES = ("said", "seen", "inferred", "answered")


class PlaytestError(RuntimeError):
    pass


# --- Places and project settings --------------------------------------------

def home():
    if chosen := os.environ.get("PLAYTEST_HOME"):
        return Path(chosen).expanduser().resolve()
    return Path.home() / ("Movies" if sys.platform == "darwin" else "Videos") / "Playtests"


def models():
    folder = home() / "models"
    found = sorted(folder.glob("ggml-*.bin"))
    speech = next((m for m in found if "silero" in m.name), None)
    # Prefer the large model; the small ones miss unusual names and mutters.
    whisper = sorted((m for m in found if "silero" not in m.name), key=lambda m: ("large" not in m.name, m.name))
    return (whisper[0] if whisper else None), speech


def glossary_terms(path):
    """The term at the start of each list item, table row or 'term: meaning' line."""
    terms = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith(("#", "<!--", "```")) or re.fullmatch(r"[|:\- ]+", line):
            continue
        listed = re.match(r"^(?:[-*+]|\d+\.)\s+|^\|\s*", line)
        text = line[listed.end():] if listed else line
        parts = re.split(r"\s*\|\s*|:\s|:$|\s[\u2013\u2014-]\s|\t", text, maxsplit=1)
        if not listed and len(parts) == 1 and len(text.split()) > 3:
            continue  # a sentence, not an entry
        term = parts[0].strip(" *_`:")
        if term and len(term.split()) <= 5 and term.lower() not in ("term", "name", "word"):
            terms.append(term)
    return terms


def project_settings(project):
    """Settings and any problem with them. Every setting is optional."""
    found, problems = {"terms": [], "glossaries": [], "language": "en"}, []
    path = project / CONFIG / "project.json"
    if path.exists():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(saved, dict):
                raise ValueError("expected an object")
            for key, value in saved.items():
                if key not in SETTINGS:
                    problems.append(f"{path}: unknown setting '{key}'")
                elif not isinstance(value, SETTINGS[key]) or (
                    isinstance(value, list) and not all(isinstance(v, str) and v.strip() for v in value)
                ):
                    problems.append(f"{path}: '{key}' has the wrong type")
                else:
                    found[key] = value
        except (OSError, ValueError) as error:
            problems.append(f"{path}: cannot be read: {error}")
    terms = list(found["terms"])
    for name in found["glossaries"]:
        try:
            terms += glossary_terms(project / name)
        except (OSError, ValueError) as error:
            problems.append(f"Glossary {name}: cannot be read: {error}")
    found["terms"] = list(dict.fromkeys(term.strip() for term in terms))
    notes = project / CONFIG / "project.md"
    return found, problems, str(notes) if notes.exists() else None


# --- Sessions ----------------------------------------------------------------

def load(folder):
    folder = Path(folder).expanduser().resolve()
    try:
        session = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PlaytestError(f"{folder} is not a playtest session: {error}") from error
    return folder, session


def read(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except ValueError as error:
        raise PlaytestError(f"{path} is not valid JSON: {error}") from error


def parts(folder):
    """Recordings in this session, after settling any whose watcher died."""
    found = []
    for path in sorted((folder / "recording").glob("part-*.json")):
        record = read(path, {})
        running = not record.get("ended")
        if running and not (record.get("watcher") and capture.alive(record["watcher"])):
            running = False
            try:
                with Obs() as obs:
                    if obs.call("GetRecordStatus")["outputActive"]:
                        record["unwatched"] = running = True
            except ObsError:
                pass
            if not running:
                record.update(ended=time.strftime("%Y-%m-%dT%H:%M:%S%z"), reason="the watcher stopped")
                save(path, record)
        video = path.parent / record.get("file", path.stem + ".mp4")
        if not running and "seconds" not in record:
            record["seconds"] = duration(video)
            record["file"] = video.name
            save(path, record)
        found.append({**record, "running": running, "number": int(path.stem[5:]),
                      "record": path, "video": video})
    return sorted(found, key=lambda part: part["number"])


def duration(video):
    done = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                          capture_output=True, text=True)
    try:
        return round(float(done.stdout), 1)
    except ValueError:
        return 0.0


def clock(seconds, part=1, several=False):
    seconds = int(seconds)
    hours, minutes, left = seconds // 3600, seconds // 60 % 60, seconds % 60
    text = f"{hours}:{minutes:02}:{left:02}" if hours else f"{minutes}:{left:02}"
    return f"{part}/{text}" if several else text


def moment(text):
    """'3:12', '1:03:12' or, in the second recording of a session, '2/3:12'."""
    match = re.fullmatch(r"(?:(\d+)/)?((?:\d+:)?\d+:\d{2})(?:\.\d+)?", str(text).strip())
    if not match:
        raise PlaytestError(f"'{text}' is not a time. Use 3:12, 1:03:12 or 2/3:12.")
    seconds = 0
    for piece in match[2].split(":"):
        seconds = seconds * 60 + int(piece)
    return int(match[1] or 1), seconds


def left_out(session, number):
    return [(a, b) for part, a, b in session["left_out"] if part == number]


def inside(spans, start, end):
    return any(start < b and end > a for a, b in spans)


def missing_time(part):
    """Seconds the watcher saw that the file does not hold."""
    return max(0, round(part.get("watched_seconds", 0) - part.get("seconds", 0), 1))


# --- Commands ----------------------------------------------------------------

def doctor(args):
    """Report what is ready. Opens nothing and records nothing."""
    whisper, vad = models()
    tools = {name: shutil.which(name) for name in ("ffmpeg", "ffprobe", "whisper-cli", "whisper-vad-speech-segments")}
    problems = [f"{name} is not installed" for name, path in tools.items() if not path]
    if not whisper:
        problems.append(f"No Whisper model in {home() / 'models'}")
    if not vad:
        problems.append(f"No Silero speech model in {home() / 'models'}")
    try:
        with Obs() as obs:
            found = "OBS " + obs.call("GetVersion")["obsVersion"]
    except ObsError as error:
        found = "not open" if not capture.obs_running() else str(error)
        if server_settings()["enabled"] is not True:
            problems.append("OBS is not installed, has never been opened or has its WebSocket server off")
    settings, setting_problems, rules = project_settings(Path(args.project).resolve())
    _, used, unused = transcript.prompt(settings["terms"])
    return {"ready": not (problems or setting_problems), "problems": problems + setting_problems, "obs": found,
            "home": str(home()), "model": whisper and whisper.name, "project_rules": rules,
            "terms_used": len(used), "terms_that_did_not_fit": unused}


def apps(_):
    if not capture.MAC:
        capture.launch()
    return capture.apps()


def new(args):
    project = Path(args.project).resolve()
    settings, problems, rules = project_settings(project)
    if problems and not args.ignore_settings_problems:
        raise PlaytestError("Fix these or repeat with --ignore-settings-problems:\n" + "\n".join(problems))
    if not args.app and not args.whole_display:
        raise PlaytestError("Name what to record with --app, or use --whole-display.")
    slug = re.sub(r"[^a-z0-9]+", "-", args.name.lower()).strip("-") or "session"
    folder = home() / "sessions" / f"{time.strftime('%Y%m%d-%H%M%S')}-{slug}"
    if folder.resolve().is_relative_to(project):
        raise PlaytestError(f"{folder} is inside the project. Set PLAYTEST_HOME to a folder outside it.")
    (folder / "recording").mkdir(parents=True)
    (folder / "cards").mkdir()
    if os.name != "nt":
        folder.chmod(0o700)
    save(folder / "session.json", {
        "schema": "playtest-feedback.session.v1", "name": args.name, "project": str(project),
        "build": args.build or "unknown", "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "target": {"app": args.app, "whole_display": args.whole_display, "display": args.display, "mic": args.mic},
        "settings": settings, "settings_problems": problems, "left_out": [], "check": None,
    })
    return {"session": str(folder), "captures": "the whole display and all sound" if args.whole_display
            else "one app's windows and sound" + (", and the menu bar" if capture.MAC else ""), "microphone": args.mic or "system default",
            "build": args.build or "unknown", "project_rules": rules, "settings_problems": problems}


def check(args):
    """Record a few seconds and measure the file itself."""
    folder, session = load(args.session)
    capture.launch()
    trial = folder / "check"
    trial.mkdir(exist_ok=True)
    with Obs(events=capture.METERS) as obs:
        before = capture.prepare(obs, session["target"], trial, "check")
        remember(folder, before)
        try:
            capture.start(obs)
            levels = capture.meter(obs, args.seconds)
            is_blank = capture.blank(obs)
            video = Path(capture.finish(obs))
        finally:
            capture.restore(obs, before)
    picture = trial / "picture.jpg"
    transcript.run("ffmpeg", "-v", "error", "-y", "-ss", max(0, args.seconds / 2), "-i", video,
                   "-frames:v", 1, "-vf", "scale=1280:-2", picture)
    sound = {name: loudest(video, track) for name, track in (("voice", 1), ("app_sound", 2))}
    problems = []
    if is_blank:
        problems.append("The picture is blank. The app may be closed, hidden or on another display.")
    if sound["voice"] < -50:
        problems.append("No voice was recorded. Check the microphone and its permission.")
    if sound["app_sound"] < -70:
        problems.append("No app sound was recorded. That is fine if the app was silent or sound isn't wanted.")
    tracks = [transcript.samples(transcript.extract(video, track, trial / f"{time.time_ns()}-{track}.wav")) for track in (1, 2)]
    for spare in trial.glob("*.wav"):
        spare.unlink()
    leak = transcript.leak(*tracks)
    if leak > 0.15:
        problems.append("The app's sound is reaching the microphone. Headphones fix it. Otherwise quiet remarks get lost under it.")
    elif sound["app_sound"] < -40:
        problems.append("The app was nearly silent, so this couldn't test whether its sound reaches the microphone. Check again while it plays.")
    peak, silent = levels.get(capture.VOICE, (0, 1))
    result = {"picture": str(picture), "voice_db": sound["voice"], "app_sound_db": sound["app_sound"],
              "leak": leak,
              "problems": problems, "mic_gated": peak > 0 and silent > 0.2}  # a few zeros are normal at startup
    if result["mic_gated"]:
        result["note"] = ("This microphone sends exact silence between words, so a microphone that "
                          "disconnects during play can't be told apart from a quiet tester.")
    session["check"] = result
    save(folder / "session.json", session)
    return result


def loudest(video, track):
    done = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-map", f"0:a:{track}", "-af", "volumedetect",
                           "-f", "null", "-"], capture_output=True, text=True)
    found = re.search(r"max_volume: (-?[\d.]+|-inf) dB", done.stderr)
    return max(-91.0, float(found[1])) if found else -91.0


def remember(folder, before):
    """Keep the tester's own OBS setup, even if an earlier crash left ours selected."""
    path = folder / "obs-before.json"
    earlier = read(path, {})
    for key, value in before.items():
        if value == capture.NAME:
            before[key] = earlier.get(key, value)
    save(path, before)


def record(args):
    folder, session = load(args.session)
    known = parts(folder)
    if any(part["running"] for part in known):
        raise PlaytestError("This session is already recording.")
    if not session["check"]:
        raise PlaytestError("Run check first, so a silent microphone isn't found after the session.")
    if session["check"]["problems"] and not args.accept_gap:
        raise PlaytestError("The last check found a problem. Fix it and check again, or repeat with "
                            "--accept-gap once the tester agrees:\n" + "\n".join(session["check"]["problems"]))
    if args.pid and not capture.alive(args.pid):
        raise PlaytestError(f"No app is running as process {args.pid}.")
    capture.launch()
    number = len(known) + 1
    path = folder / "recording" / f"part-{number}.json"
    with Obs() as obs:
        before = capture.prepare(obs, session["target"], path.parent, path.stem)
        remember(folder, before)
        try:
            capture.start(obs)
        except ObsError:
            capture.restore(obs, before)
            raise
    save(path, {"started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "pid": args.pid, "before": before,
                "file": path.stem + ".mp4", "events": [], "mic_gated": session["check"]["mic_gated"],
                "accepted_gaps": session["check"]["problems"]})
    # Detached, so the recording outlives this command and the agent's time limits.
    apart = {"creationflags": 0x00000008 | 0x00000200} if os.name == "nt" else {"start_new_session": True}
    with (path.with_suffix(".log")).open("w") as log:
        subprocess.Popen([sys.executable, "-B", str(Path(capture.__file__).resolve()), str(path)],
                         stdin=subprocess.DEVNULL, stdout=log, stderr=log, **apart)
    for _ in range(40):
        time.sleep(0.25)
        if read(path, {}).get("watcher"):
            capture.tell("Recording. Go ahead and play.")  # they are looking at the app, not the chat
            return {"recording": True, "part": number,
                    "ends_when": "the app closes or you run stop" if args.pid else "you run stop"}
    raise PlaytestError(f"OBS is recording but nothing is watching it. See {path.with_suffix('.log')}.")


def stop(args):
    folder, _ = load(args.session)
    active = [part for part in parts(folder) if part["running"]]
    for part in active:
        if part.get("unwatched"):
            with Obs() as obs:
                video = capture.finish(obs)
                part_record = read(part["record"], {})
                part_record.update(ended=time.strftime("%Y-%m-%dT%H:%M:%S%z"), reason="stopped", file=Path(video).name)
                save(part["record"], part_record)
                capture.restore(obs, part["before"])
        else:
            part["record"].with_suffix(".stop").touch()
    return wait(args)


def wait(args):
    """Return when the recording ends. Safe to repeat after a time limit."""
    folder, _ = load(args.session)
    end = time.monotonic() + args.timeout
    while any(part["running"] for part in parts(folder)):
        if time.monotonic() > end:
            return {"still_recording": True}
        time.sleep(1)
    return status(args)


def status(args):
    folder, session = load(args.session)
    known = parts(folder)
    notes, filing = folder / "notes.json", read(folder / "filing.json", {})
    transcript_done = (folder / "transcript.json").exists() and {
        p["number"] for p in known} <= set(read(folder / "transcript.json", {}).get("parts", []))
    review = notes_problems(folder, session) if transcript_done and notes.exists() else None
    if not known:
        step = "check, then record"
    elif any(p["running"] for p in known):
        step = "recording"
    elif not transcript_done:
        step = "transcribe"
    elif review is None or review:
        step = "finish notes.json, then run check-notes"
    elif not (folder / "readout.md").exists():
        step = "write readout.md"
    else:
        step = "the tester reads the readout and chooses what to file"
    size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    return {"session": str(folder), "build": session["build"], "next": step, "megabytes": round(size / 1e6, 1),
            "recordings": [{"part": p["number"], "file": str(p["video"]), "length": clock(p.get("seconds", 0)),
                            "ended": p.get("reason"), "missing_seconds": missing_time(p), "events": p["events"],
                            "running": p["running"], "unwatched": p.get("unwatched", False)} for p in known],
            "review_problems": review, "filing": filing}


def sessions(_):
    return [str(p.parent) for p in sorted((home() / "sessions").glob("*/session.json"))]


def transcribe(args):
    """Runs here. Prints no transcript text, so the tester can still leave parts out."""
    folder, session = load(args.session)
    known = parts(folder)
    if not known or any(p["running"] for p in known):
        raise PlaytestError("Wait for the recording to end first.")
    whisper, vad = models()
    if not whisper or not vad:
        raise PlaytestError("A model is missing. Run doctor.")
    settings = session["settings"]
    say = lambda line: print(line, file=sys.stderr, flush=True)
    passages, gaps = [], []
    for part in known:
        number, work = part["number"], folder / "work"
        work.mkdir(exist_ok=True)
        if not part["seconds"]:
            gaps.append({"part": number, "start": 0, "end": 0, "what": "this recording can't be played"})
            continue
        heard = {}
        for who, track in (("voice", 1), ("app", 2)):
            wav = transcript.extract(part["video"], track, work / f"part-{number}-{who}.wav")
            heard[who], missed = transcript.transcribe(
                wav, work, whisper, vad, settings["terms"], settings["language"], left_out(session, number),
                who == "voice", say)
            if who == "voice":
                gaps += [{"part": number, **gap} for gap in missed]
        transcript.mark_app_speech(heard["voice"], heard["app"])
        guesses = [{**gap, "text": gap.pop("maybe")} for gap in gaps if gap["part"] == number and "maybe" in gap]
        transcript.mark_app_speech(guesses, heard["app"])
        echoes = {(g["start"], g["end"], g["what"]) for g in guesses if g["maybe_app"]}
        gaps = [g for g in gaps if g["part"] != number or (g["start"], g["end"], g["what"]) not in echoes]
        passages += [{"who": who, "part": number, **p} for who in heard for p in heard[who]]
    passages.sort(key=lambda p: (p["part"], p["start"]))
    counts = {"voice": 0, "app": 0}
    for passage in passages:
        counts[passage["who"]] += 1
        passage["id"] = passage["who"][0] + str(counts[passage["who"]])
    path = folder / "transcript.json"
    _, used, unused = transcript.prompt(settings["terms"])
    made = {"made_with": f"whisper.cpp, {whisper.name}", "language": settings["language"], "terms_used": used,
            "terms_that_did_not_fit": unused, "parts": [p["number"] for p in known], "passages": passages, "gaps": gaps}
    if path.exists() and read(path, {}) != made:  # never overwrite an earlier result
        kept = 1 + len(list(folder.glob("transcript-earlier-*.json")))
        path.rename(folder / f"transcript-earlier-{kept}.json")
    save(path, made)
    render_transcript(folder, session)
    return {"transcript": str(folder / "transcript.md"), "tester_passages": counts["voice"],
            "app_passages": counts["app"], "gaps": len(gaps), "terms_that_did_not_fit": unused}


def shown(folder, session):
    """Transcript with corrections applied and left-out parts gone."""
    made = read(folder / "transcript.json", None)
    if made is None:
        raise PlaytestError("Transcribe the session first.")
    fixes = read(folder / "corrections.json", {})
    for passage in made["passages"]:
        passage["corrected"] = fixes.get(passage["id"])
    for key in ("passages", "gaps"):
        made[key] = [p for p in made[key] if not inside(left_out(session, p["part"]), p["start"], p["end"])]
    return made


def render_transcript(folder, session):
    made, several = shown(folder, session), len(parts(folder)) > 1
    lines = [f"# Transcript: {session['name']}", "", f"Build: {session['build']}. Made with {made['made_with']}.",
             "`v` is the tester, `a` is the app's own sound. `[?]` marks a word the recognizer doubted.", ""]
    rows = []
    for p in made["passages"]:
        text = p["marked"]
        if p["corrected"]:
            text = f"~~{p['text']}~~ → {p['corrected']}"
        flags = [f for f, on in (("unsure", p["unsure"] and not p["corrected"]),
                                 ("may be the app's voice", p.get("maybe_app"))) if on]
        who = "" if p["who"] == "voice" else "(app) "
        rows.append((p["part"], p["start"], f"- {p['id']} [{clock(p['start'], p['part'], several)}] {who}{text}"
                     + (f" _({', '.join(flags)})_" if flags else "")))
    rows += [(g["part"], g["start"], f"- gap [{clock(g['start'], g['part'], several)} to "
              f"{clock(g['end'], g['part'], several)}] {g['what']}") for g in made["gaps"]]
    rows += [(part, a, f"- left out [{clock(a, part, several)} to {clock(b, part, several)}] at the tester's request")
             for part, a, b in session["left_out"]]
    (folder / "transcript.md").write_text("\n".join(lines + [r[2] for r in sorted(rows)]) + "\n", encoding="utf-8")


def exclude(args):
    folder, session = load(args.session)
    (part, start), (other, end) = moment(args.start), moment(args.end)
    if part != other or end <= start:
        raise PlaytestError("Give a start and a later end in the same recording.")
    session["left_out"].append([part, start, end])
    save(folder / "session.json", session)
    if (folder / "transcript.json").exists():
        render_transcript(folder, session)
    pictures = [s["sheet"] for s in read(folder / "stills/index.json", [])
                if s["part"] == part and any(start <= t <= end for t in s["times"])]
    return {"left_out": session["left_out"], "pictures_not_to_open": pictures}


def correct(args):
    folder, session = load(args.session)
    if args.passage not in {p["id"] for p in shown(folder, session)["passages"]}:
        raise PlaytestError(f"There is no passage {args.passage}.")
    fixes = read(folder / "corrections.json", {})
    fixes[args.passage] = args.text
    save(folder / "corrections.json", fixes)
    render_transcript(folder, session)
    return {args.passage: args.text}


def stills(args):
    """Pictures from the recording, nine to a sheet unless one moment is asked for."""
    folder, session = load(args.session)
    if args.at:
        number, first = moment(args.at)
        last, every, per_sheet, width = first + 0.5, 1, 1, 1920
    else:
        number, first = moment(args.start)
        other, last = moment(args.end) if args.end else (number, None)
        every, per_sheet, width = args.every, 9, 640
        if other != number:
            raise PlaytestError("Give times from one recording.")
    part = next((p for p in parts(folder) if p["number"] == number and not p["running"]), None)
    if part is None:
        raise PlaytestError(f"There is no finished recording {number}.")
    last = min(last if last is not None else part["seconds"], part["seconds"] - 0.1)
    hidden, times, at = left_out(session, number), [], float(first)
    while at <= last:
        if not inside(hidden, at - 0.5, at + 0.5):
            times.append(round(at, 1))
        at += every
    if not times:
        raise PlaytestError("Nothing to show there: it is past the end or was left out.")
    if len(times) > 900:
        raise PlaytestError(f"That is {len(times)} pictures. Use a shorter stretch or a larger --every.")
    output = folder / "stills"
    output.mkdir(exist_ok=True)

    def grab(at):
        path = output / f"{number}-{int(at * 10):07d}-{width}.jpg"
        if not path.exists():
            transcript.run("ffmpeg", "-v", "error", "-y", "-ss", at, "-i", part["video"], "-frames:v", 1,
                           "-vf", f"scale={width}:-2", "-q:v", 3, path)
        return path
    with ThreadPoolExecutor(4) as pool:
        frames = list(pool.map(grab, times))
    index, made = read(output / "index.json", []), []
    for i in range(0, len(times), per_sheet):
        batch, when = frames[i:i + per_sheet], times[i:i + per_sheet]
        sheet = batch[0]
        if per_sheet > 1:
            sheet = output / f"sheet-{number}-{int(when[0]):05d}-every-{every:g}-to-{int(when[-1]):05d}.jpg"
            inputs = [x for frame in batch for x in ("-i", frame)]
            chain = "".join(f"[{n}]" for n in range(len(batch))) + f"concat=n={len(batch)}:v=1,tile=3x3:padding=6[out]"
            transcript.run("ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", chain,
                           "-map", "[out]", "-frames:v", 1, "-q:v", 3, sheet)
        made.append({"sheet": str(sheet), "part": number, "times": when})
    save(output / "index.json", [s for s in index if s["sheet"] not in {m["sheet"] for m in made}] + made)
    several = len(parts(folder)) > 1
    return [{"sheet": m["sheet"], "left_to_right_then_down": [clock(t, number, several) for t in m["times"]]} for m in made]


# --- Notes -------------------------------------------------------------------

def spans(ids):
    """Expand 'v2-v8' into single passage names."""
    for item in ids:
        match = re.fullmatch(r"([va])(\d+)-\1?(\d+)", item)
        yield from (f"{match[1]}{n}" for n in range(int(match[2]), int(match[3]) + 1)) if match else (item,)


def squash(text):
    return re.sub(r"[^\w]+", " ", text.lower()).strip()


def picture_gaps(folder, session, notes):
    """Stretches of picture no one reviewed, per recording."""
    found = []
    for part in parts(folder):
        seen = []
        for span in notes.get("picture", []):
            (number, a), (_, b) = moment(span["from"]), moment(span["to"])
            if number == part["number"]:
                seen.append((a, b))
        at = 0
        for a, b in sorted([*seen, *left_out(session, part["number"])]) + [(part["seconds"], part["seconds"])]:
            if a - at > 1:
                found.append((part["number"], at, a))
            at = max(at, b)
    return found


def notes_problems(folder, session):
    """What still stops these notes being a complete account of the session."""
    made, notes = shown(folder, session), read(folder / "notes.json", None)
    if notes is None:
        return ["notes.json doesn't exist yet."]
    found, filing = [], read(folder / "filing.json", {})
    by_id = {p["id"]: p for p in made["passages"]}
    covered, seen = set(spans(notes.get("not_feedback", []))), set()
    for note in notes.get("notes", []):
        name = note.get("id", "a note without an id")
        cited = list(spans(note.get("passages", [])))
        covered.update(cited)
        if name in seen:
            found.append(f"{name}: this id is used twice.")
        seen.add(name)
        for field in ("id", "at", "text"):
            if not note.get(field):
                found.append(f"{name}: '{field}' is missing.")
        if note.get("at"):
            try:
                moment(note["at"])
            except PlaytestError as error:
                found.append(f"{name}: {error}")
        if note.get("basis") not in BASES:
            found.append(f"{name}: basis must be one of {', '.join(BASES)}.")
        if note.get("outcome") not in OUTCOMES:
            found.append(f"{name}: outcome must be one of {', '.join(OUTCOMES)}.")
        if unknown := [p for p in cited if p not in by_id]:
            found.append(f"{name}: no such passage: {', '.join(unknown)}.")
        if note.get("basis") == "said" and not any(p.startswith("v") for p in cited):
            found.append(f"{name}: 'said' needs a passage in the tester's voice.")
        for field in ("quote", "suggestion"):
            # An answer given after the session isn't in the transcript to check against.
            if (quote := note.get(field)) and note.get("basis") != "answered":
                said = [squash(" ".join(filter(None, (by_id[p]["text"], by_id[p]["corrected"]))))
                        for p in cited if p in by_id and p.startswith("v") and not by_id[p].get("maybe_app")]
                if not any(squash(piece) in " ".join(said) for piece in [quote]):
                    found.append(f"{name}: the {field} isn't in the tester's cited words.")
        if note.get("outcome") == "card":
            found += card_problems(folder, name, note, [by_id[p] for p in cited if p in by_id])
        if note.get("outcome") == "addition" and not note.get("target"):
            found.append(f"{name}: name the existing card in 'target'.")
        if note.get("outcome") == "none" and not note.get("why"):
            found.append(f"{name}: say why nothing follows from it.")
    for span in notes.get("picture", []):
        try:
            if moment(span["from"])[0] != moment(span["to"])[0]:
                found.append("A 'picture' entry runs across two recordings.")
        except (KeyError, PlaytestError) as error:
            found.append(f"A 'picture' entry needs a 'from' and a 'to' time: {error}")
    loose = [p["id"] for p in made["passages"]
             if p["who"] == "voice" and not p.get("maybe_app") and p["id"] not in covered]
    if loose:
        found.append(f"Not yet noted or marked as not feedback: {', '.join(loose)}.")
    used = {note.get("card") for note in notes.get("notes", [])} | set(filing)
    for card in sorted((folder / "cards").glob("*.md")):
        if card.name not in {Path(c).name for c in used if c}:
            found.append(f"cards/{card.name} belongs to no note.")
    return found


def card_problems(folder, name, note, passages):
    card = folder / "cards" / Path(note.get("card") or "missing").name
    if not note.get("card") or not card.is_file():
        return [f"{name}: its card draft isn't in {folder / 'cards'}."]
    text, found = card.read_text(encoding="utf-8"), []
    private = [str(Path.home()), str(folder)]
    if any(path in text for path in private) or re.search(r"/(Users|home)/|[A-Z]:.Users\b", text):
        found.append(f"{name}: {card.name} contains a path on this machine.")
    if any(p["unsure"] and not p["corrected"] for p in passages) and "unclear" not in text.lower():
        found.append(f"{name}: {card.name} rests on words that were unclear and doesn't say so.")
    return found


def check_notes(args):
    """Check notes.json and write the readable notes."""
    folder, session = load(args.session)
    found, notes = notes_problems(folder, session), read(folder / "notes.json", {})
    made, known, filing = shown(folder, session), parts(folder), read(folder / "filing.json", {})
    several = len(known) > 1
    lines = [f"# Playtest notes: {session['name']}", "", f"Build: {session['build']}",
             f"Session: {folder.name}", "", "One person's session. It says nothing about players in general.", ""]
    if found:
        lines += ["> **This review is unfinished.**", *(f"> - {item}" for item in found), ""]
    for outcome, title in zip(OUTCOMES, ("Cards", "Additions to existing cards", "Questions for the tester",
                                         "Worth protecting", "No action")):
        chosen = [n for n in notes.get("notes", []) if n.get("outcome") == outcome]
        if chosen:
            lines += [f"## {title}", ""]
        for n in chosen:
            lines.append(f"- **{n.get('at')}** ({n.get('basis')}) {n.get('text')}")
            for field, label in (("quote", "Tester"), ("suggestion", "Their suggestion, not a requirement"),
                                 ("target", "Existing card"), ("card", "Draft"), ("why", "Why")):
                if n.get(field):
                    lines.append(f"  - {label}: {n[field]}")
            entry = filing.get(Path(n.get("card") or "").name)
            if entry:
                lines.append(f"  - Filing: {entry.get('filed_as') or 'approved, not yet filed'}")
                draft = folder / "cards" / Path(n["card"]).name
                if digest(draft) != entry["sha256"]:
                    lines.append("  - Correction: the draft was reworded after it was approved. The approved text is what gets filed.")
        if chosen:
            lines.append("")
    gaps = [f"Recording {p['number']} ran {clock(p['seconds'])} and ended because: {p.get('reason')}."
            + (f" About {missing_time(p):g} seconds are missing at the end." if missing_time(p) > 5 else "") for p in known]
    for earlier, later in zip(known, known[1:]):
        began = [time.mktime(time.strptime(p["started"][:19], "%Y-%m-%dT%H:%M:%S")) for p in (earlier, later)]
        gaps.append(f"Nothing was recorded for about {max(0, began[1] - began[0] - earlier['seconds']):.0f} seconds "
                    f"between recordings {earlier['number']} and {later['number']}.")
    gaps += [f"{clock(e['at'], p['number'], several)}: {e['kind']} {e['what']}" for p in known for e in p["events"]]
    gaps += [f"Accepted before recording: {g}" for p in known for g in p.get("accepted_gaps", [])]
    gaps += [f"{clock(g['start'], g['part'], several)} to {clock(g['end'], g['part'], several)}: {g['what']}" for g in made["gaps"]]
    gaps += [f"{clock(a, part, several)} to {clock(b, part, several)}: picture not reviewed"
             for part, a, b in (picture_gaps(folder, session, notes) if not any("picture" in f for f in found) else [])]
    gaps += [f"{clock(a, part, several)} to {clock(b, part, several)}: left out at the tester's request" for part, a, b in session["left_out"]]
    if made["terms_that_did_not_fit"]:
        gaps.append("Terms that didn't fit in the recognizer's prompt: " + ", ".join(made["terms_that_did_not_fit"]))
    gaps += [f"Project settings: {p}" for p in session["settings_problems"]]
    lines += ["## Recording and gaps", "", *(f"- {gap}" for gap in gaps), ""]
    (folder / "notes.md").write_text("\n".join(lines), encoding="utf-8")
    return {"complete": not found, "problems": found, "notes": str(folder / "notes.md")}


# --- Filing ------------------------------------------------------------------

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def approve(args):
    """Freeze the drafts the tester approved. Later rewording can't change them."""
    folder, session = load(args.session)
    if problems := notes_problems(folder, session):
        raise PlaytestError("Finish the review first:\n" + "\n".join(problems))
    drafts = {card.name: card for card in sorted((folder / "cards").glob("*.md"))}
    chosen = list(drafts) if args.all_except is not None else [Path(c).name for c in args.card]
    skipped = {Path(c).name for c in args.all_except or []}
    if unknown := (set(chosen) | skipped) - set(drafts):
        raise PlaytestError(f"No such draft: {', '.join(sorted(unknown))}")
    path, frozen = folder / "filing.json", folder / "approved"
    filing = read(path, {})
    frozen.mkdir(exist_ok=True)
    for name in chosen:
        if name in skipped or name in filing:
            continue
        shutil.copyfile(drafts[name], frozen / name)
        filing[name] = {"sha256": digest(frozen / name), "approved": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "filed_as": None}
        save(path, filing)
    return {"file_these": [str(frozen / n) for n, e in filing.items() if not e["filed_as"]],
            "already_filed": {n: e["filed_as"] for n, e in filing.items() if e["filed_as"]},
            "left_as_drafts": [n for n in drafts if n not in filing]}


def filed(args):
    folder, _ = load(args.session)
    path, name = folder / "filing.json", Path(args.card).name
    filing = read(path, {})
    if name not in filing:
        raise PlaytestError(f"The tester hasn't approved {name}.")
    if digest(folder / "approved" / name) != filing[name]["sha256"]:
        raise PlaytestError(f"approved/{name} changed after it was approved.")
    if filing[name]["filed_as"] not in (None, args.as_id):
        raise PlaytestError(f"{name} was already filed as {filing[name]['filed_as']}.")
    filing[name]["filed_as"] = args.as_id
    save(path, filing)
    return {name: args.as_id}


def parser():
    top = argparse.ArgumentParser(description=__doc__)
    commands = top.add_subparsers(required=True)

    def add(function, *names, session=True, **options):
        command = commands.add_parser(function.__name__.replace("_", "-"), help=(function.__doc__ or "").split("\n")[0])
        command.set_defaults(run=function)
        if session:
            command.add_argument("session")
        for name in names:
            command.add_argument(name)
        for name, settings in options.items():
            command.add_argument("--" + name.replace("_", "-"), **settings)
        return command

    flag = {"action": "store_true"}
    add(doctor, session=False, project={"default": "."})
    add(apps, session=False)
    add(sessions, session=False)
    add(new, session=False, project={"default": "."}, name={"required": True}, app={}, build={}, mic={},
        display={"type": int, "default": 0}, whole_display=flag, ignore_settings_problems=flag)
    add(check, seconds={"type": float, "default": 8})
    add(record, pid={"type": int}, accept_gap=flag)
    add(wait, timeout={"type": float, "default": 540})
    add(stop, timeout={"type": float, "default": 60})
    add(status)
    add(transcribe)
    add(exclude, "start", "end")
    add(correct, "passage", "text")
    add(stills, at={}, start={"default": "0:00"}, end={}, every={"type": float, "default": 10})
    add(check_notes)
    add(approve, all_except={"nargs": "*"}).add_argument("--card", nargs="*", default=[])
    add(filed, "card", "as_id")
    return top


def main():
    args = parser().parse_args()
    try:
        result = args.run(args)
    except (PlaytestError, ObsError, transcript.TranscriptError) as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
