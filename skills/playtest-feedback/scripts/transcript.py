"""Turn one recording's voice and app tracks into timed passages, on this machine."""

import array
import difflib
import hashlib
import json
import math
import operator
import re
import subprocess
import wave

RATE = 16000
LONGEST = 28  # seconds: Whisper hears 30 at a time
ENOUGH = 10  # join pieces only up to here, so each passage has a useful time
PROMPT_LIMIT = 500  # characters, safely under Whisper's 224-token prompt
# Words Whisper tends to produce from noise. They are kept but marked.
FILLER = {"you", "thank you", "thanks", "thanks for watching", "thank you for watching", "bye", ""}


class TranscriptError(RuntimeError):
    pass


def run(*command):
    done = subprocess.run([str(part) for part in command], capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise TranscriptError(f"{command[0]} failed: {done.stderr.strip()[-400:]}")
    return done.stdout


def extract(recording, track, output):
    """One audio track as the 16 kHz mono WAV whisper.cpp needs."""
    if not output.exists():
        temporary = output.with_name("partial-" + output.name)
        run("ffmpeg", "-v", "error", "-y", "-i", recording, "-map", f"0:a:{track}",
            "-ac", 1, "-ar", RATE, "-c:a", "pcm_s16le", temporary)
        temporary.replace(output)
    return output


def samples(path):
    with wave.open(str(path)) as source:
        return array.array("h", source.readframes(source.getnframes()))


def loudness(audio, step=0.1):
    """Peak of each tenth of a second, 0 to 1."""
    size = int(RATE * step)
    return [max(max(part), -min(part)) / 32768
            for part in (audio[i:i + size] for i in range(0, len(audio), size))]


def leveled(wav):
    """A copy with quiet speech raised. People mutter, and game music hides it."""
    output = wav.with_name(wav.stem + "-leveled.wav")
    if not output.exists():
        temporary = output.with_name("partial-" + output.name)
        run("ffmpeg", "-v", "error", "-y", "-i", wav, "-af", "highpass=f=90,dynaudnorm=f=250:g=9:m=30",
            "-ac", 1, "-ar", RATE, "-c:a", "pcm_s16le", temporary)
        temporary.replace(output)
    return output


def speech(wav, vad_model):
    """Where someone is talking, in seconds."""
    text = run("whisper-vad-speech-segments", "-vm", vad_model, "-f", wav, "-vt", 0.2)
    return [(float(a) / 100, float(b) / 100)
            for a, b in re.findall(r"start = ([\d.]+), end = ([\d.]+)", text)]


def utterances(regions, levels, length, left_out=()):
    """Join near pieces, split long ones at the quietest moment, drop what was left out."""
    joined = []
    for start, end in regions:
        start, end = max(0, start - 0.6), min(length, end + 0.2)  # first words start softly
        if joined and start - joined[-1][1] < 0.8 and end - joined[-1][0] <= ENOUGH:
            joined[-1][1] = end
        else:
            joined.append([start, end])
    kept = []
    for start, end in joined:
        pieces = [(start, end)]
        for a, b in left_out:
            pieces = [p for s, e in pieces for p in ((s, min(e, a)), (max(s, b), e)) if p[1] - p[0] > 0.1]
        kept += pieces
    result = []
    for start, end in kept:
        while end - start > LONGEST:
            first, last = int((start + LONGEST / 2) * 10), int((start + LONGEST) * 10)
            window = levels[first:last]
            cut = (first + window.index(min(window))) / 10 if window else start + LONGEST
            result.append((start, cut))
            start = cut
        result.append((start, end))
    return result


def unheard(levels, spoken, left_out=()):
    """Sounds on the voice track that no one transcribed, such as a muttered word."""
    floor = sorted(levels)[len(levels) // 2] if levels else 0
    limit, found = max(floor * 6, 0.02), []
    for index, level in enumerate(levels):
        at = index / 10
        if level < limit or any(a - 0.3 <= at <= b + 0.3 for a, b in [*spoken, *left_out]):
            continue
        if found and at - found[-1][1] <= 1:
            found[-1][1] = at + 0.1
        else:
            found.append([at, at + 0.1])
    return [(round(a, 1), round(b, 1)) for a, b in found if b - a >= 0.2]


def second_look(levels, spoken, length, left_out=()):
    """Audible stretches the speech detector rejected, in short overlapping pieces."""
    found, at = [], 0
    for start, end in sorted([*spoken, *left_out, (length, length)]):
        while start - at >= 1:
            stop = min(at + 6, start)
            if max(levels[int(at * 10):int(stop * 10)], default=0) >= 0.02:
                found.append((round(at, 1), round(stop, 1)))
            at = stop if stop == start else stop - 1
        at = max(at, end)
    return found


def dot(a, b):
    return sum(map(operator.mul, a, b))


def leak(voice, app):
    """How strongly the app's sound is repeated in the microphone, 0 to 1."""
    step, lags = 8, range(0, 400, 2)  # 2 kHz is plenty; up to 0.2 s of delay
    voice, app = ([sum(track[i:i + step]) / step for i in range(0, len(track) - step, step)] for track in (voice, app))
    size, best = min(len(voice), len(app)) - 400, 0
    power = math.sqrt(dot(app[:size], app[:size])) if size > 0 else 0
    for lag in lags if power > 1e4 else ():
        part = voice[lag:lag + size]
        mine = math.sqrt(dot(part, part))
        if mine:
            best = max(best, abs(dot(part, app[:size])) / (mine * power))
    return round(best, 2)


def prompt(terms):
    """As many terms as fit, and the ones that don't."""
    used, size = [], len("Glossary: .")
    for term in terms:
        if size + len(term) + 2 > PROMPT_LIMIT:
            break
        used.append(term)
        size += len(term) + 2
    return ("Glossary: " + ", ".join(used) + "." if used else ""), used, terms[len(used):]


def words(segments):
    """Text with doubtful words marked, and how sure the recognizer was overall."""
    pieces, scores = [], []
    for token in (t for segment in segments for t in segment.get("tokens", [])):
        text = token["text"]
        if text.startswith("[_"):
            continue
        scores.append(token["p"])
        if pieces and not text.startswith(" "):
            pieces[-1][0] += text
            if any(c.isalnum() for c in text):
                pieces[-1][1] = min(pieces[-1][1], token["p"])
        else:
            pieces.append([text, token["p"]])
    marked = "".join(text + "[?]" if p < 0.4 and any(c.isalnum() for c in text) else text for text, p in pieces)
    plain = "".join(text for text, _ in pieces).strip()
    return plain, marked.strip(), sum(scores) / len(scores) if scores else 0


def transcribe(wav, folder, model, vad_model, terms=(), language="en", left_out=(), twice=False, progress=print):
    """Timed passages for one track. Finished utterances are reused after an interruption."""
    audio, raised = samples(wav), leveled(wav)
    levels, length = loudness(audio), len(audio) / RATE
    spoken = utterances(speech(raised, vad_model), levels, length, left_out)
    doubtful = second_look(levels, spoken, length, left_out) if twice else []
    louder = samples(raised) if doubtful else audio
    text, _, _ = prompt(list(terms))
    key = hashlib.sha256(json.dumps([model.name, text, language]).encode()).hexdigest()[:10]
    work = folder / f"{wav.stem}-{key}"
    work.mkdir(parents=True, exist_ok=True)
    clips = [(work / f"{int(a * 1000):09d}-{int(b * 1000):09d}.wav", a, b, audio) for a, b in spoken]
    extra = [(work / f"again-{int(a * 1000):09d}-{int(b * 1000):09d}.wav", a, b, louder) for a, b in doubtful]
    waiting = [clip for clip in [*clips, *extra] if heard(clip[0]) is None]
    for first in range(0, len(waiting), 40):
        batch = waiting[first:first + 40]
        for path, a, b, source in batch:
            with wave.open(str(path), "wb") as out:
                out.setnchannels(1)
                out.setsampwidth(2)
                out.setframerate(RATE)
                # A little silence after a short clip stops Whisper guessing at a cut-off word.
                out.writeframes(source[int(a * RATE):int(b * RATE)].tobytes() + bytes(RATE))
        command = ["whisper-cli", "-m", model, "-ojf", "-np", "-l", language]
        if text:
            command += ["--prompt", text]
        try:
            run(*command, *(part for path, *_ in batch for part in ("-f", path)))
        except TranscriptError as error:
            progress(f"Some speech could not be transcribed: {error}")
        for path, *_ in batch:
            path.unlink(missing_ok=True)
        progress(f"{wav.stem}: {min(first + 40, len(waiting))} of {len(waiting)} utterances")
    passages, gaps = [], []
    for path, a, b, _ in clips:
        segments = heard(path)
        plain, marked, sure = words(segments or [])
        if segments is None or not plain:
            gaps.append({"start": round(a, 1), "end": round(b, 1),
                         "what": "could not be transcribed" if segments is None else "speech with no clear words"})
            continue
        bare = re.sub(r"[^\w ]", "", plain).strip().lower()
        passages.append({"start": round(a, 1), "end": round(b, 1), "text": plain, "marked": marked,
                         "unsure": sure < 0.6 or bare in FILLER or "[?]" in marked})
    gaps += [{"start": a, "end": b, "what": "a sound that wasn't recognized as speech"}
             for a, b in unheard(levels, spoken, left_out)]
    for path, a, b, _ in extra:
        plain = re.sub(r"[*\[(][^*\])]*[*\])]", "", words(heard(path) or [])[0]).strip()
        if re.sub(r"[^\w ]", "", plain).strip().lower() not in FILLER:
            gaps.append({"start": a, "end": b, "what": f"quiet sound, possibly \"{plain}\". Listen before using it",
                         "maybe": plain})
    return passages, sorted(gaps, key=lambda gap: gap["start"])


def heard(clip):
    try:
        return json.loads(clip.with_name(clip.name + ".json").read_text(encoding="utf-8", errors="replace"))["transcription"]
    except (OSError, ValueError, KeyError):
        return None


def mark_app_speech(voice, app):
    """Flag voice passages that are really the app's dialogue heard through the mic."""
    def plain(text):
        return re.sub(r"[^\w ]", "", text.lower()).split()
    for passage in voice:
        near = [word for other in app
                if other["start"] - 2 < passage["end"] and other["end"] + 2 > passage["start"]
                for word in plain(other["text"])]
        mine = plain(passage["text"])
        blocks = difflib.SequenceMatcher(None, mine, near, autojunk=False).get_matching_blocks()
        passage["maybe_app"] = len(mine) > 1 and sum(b.size for b in blocks) / len(mine) >= 0.6
