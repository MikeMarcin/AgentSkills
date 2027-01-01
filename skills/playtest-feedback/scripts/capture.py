"""Record one app and one voice with OBS, and watch that the recording stays good."""

import base64
import collections
import ctypes
import json
import os
from pathlib import Path
import re
import signal
import struct
import subprocess
import sys
import time

from obs import METERS, Obs, ObsError, config_dir, server_settings

NAME = "Playtest feedback"  # our own OBS profile and scene collection
PICTURE, SOUND, VOICE = "App picture", "App sound", "Voice"
TRACKS = {VOICE: {1, 2}, SOUND: {1, 3}, PICTURE: set()}  # 1 mix, 2 voice, 3 app
POLL, PATIENCE, REPEAT = 5, 20, 60  # seconds: keeps every warning inside a minute
MAC, WINDOWS = sys.platform == "darwin", os.name == "nt"


# --- OBS itself -----------------------------------------------------------

def obs_running():
    command = ["tasklist", "/FI", "IMAGENAME eq obs64.exe", "/NH"] if WINDOWS else ["pgrep", "-x", "OBS" if MAC else "obs"]
    result = subprocess.run(command, capture_output=True, text=True)
    return "obs64" in result.stdout if WINDOWS else result.returncode == 0


def launch():
    """Open OBS if needed, without the safe-mode question a past crash would raise."""
    try:
        Obs().close()
        return
    except ObsError as error:
        if error.code == 4009:
            raise
    if obs_running():
        raise ObsError("OBS is open but not answering. Close any question it is showing and turn on "
                       "Tools > WebSocket Server Settings > Enable WebSocket server.")
    if server_settings()["enabled"] is False:
        raise ObsError("OBS's WebSocket server is off. Open OBS and turn on "
                       "Tools > WebSocket Server Settings > Enable WebSocket server.")
    # OBS 32 dropped --disable-shutdown-check. It asks about safe mode when an empty
    # marker is left from a crash, and waits on that question before it can record.
    for marker in (config_dir() / ".sentinel").glob("run_*"):
        if marker.is_file() and marker.stat().st_size == 0:
            marker.unlink()
    flags = ["--disable-updater", "--disable-missing-files-check"]
    quiet = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if MAC:
        subprocess.run(["open", "-g", "-a", "OBS", "--args", *flags], check=True, **quiet)
    elif WINDOWS:
        folder = Path(os.environ["ProgramFiles"]) / "obs-studio/bin/64bit"
        subprocess.Popen([str(folder / "obs64.exe"), *flags], cwd=folder, **quiet)
    else:
        subprocess.Popen(["obs", *flags], start_new_session=True, **quiet)
    for _ in range(60):
        time.sleep(0.5)
        try:
            Obs().close()
            time.sleep(1)  # it answers slightly before its scenes are ready
            return
        except ObsError as error:
            if error.code == 4009:
                raise
    raise ObsError("OBS opened but did not answer within 30 seconds. Check its window for a question.")


# --- What to record -------------------------------------------------------

def apps():
    """Apps or windows that can be recorded, as {app, pid, name}."""
    if MAC:
        # OBS 33 crashes when asked for its own application list, so ask macOS.
        text = subprocess.run(["lsappinfo", "list"], capture_output=True, text=True).stdout
        found = []
        for entry in re.split(r"\n(?=\s*\d+\) )", text):
            name = re.search(r'\d+\) "([^"]*)"', entry)
            bundle = re.search(r'bundleID="([^"]+)"', entry)
            pid = re.search(r"pid = (\d+)", entry)
            if name and pid and 'type="Foreground"' in entry:
                found.append({"app": bundle and bundle[1], "pid": int(pid[1]), "name": name[1]})
        return found
    with Obs() as obs:
        kind, prop = ("window_capture", "window") if WINDOWS else ("xcomposite_input", "capture_window")
        scene, probe = obs.call("GetSceneList")["currentProgramSceneName"], "Playtest window list"
        obs.call("CreateInput", sceneName=scene, inputName=probe, inputKind=kind, sceneItemEnabled=False)
        try:
            items = obs.call("GetInputPropertiesListPropertyItems", inputName=probe, propertyName=prop)
        finally:
            obs.call("RemoveInput", inputName=probe)
    return [{"app": i["itemValue"], "pid": None, "name": i["itemName"]} for i in items["propertyItems"]]


def mac_display(index=0):
    """OBS needs a display's UUID even when it records a single app."""
    frameworks = "/System/Library/Frameworks/{0}.framework/{0}"
    graphics, color, core = (
        ctypes.CDLL(frameworks.format(n)) for n in ("CoreGraphics", "ColorSync", "CoreFoundation")
    )
    ids, count = (ctypes.c_uint32 * 16)(), ctypes.c_uint32()
    graphics.CGGetActiveDisplayList(16, ids, ctypes.byref(count))  # the main display comes first
    if index >= count.value:
        raise ObsError(f"There is no display {index}; {count.value} found.")
    color.CGDisplayCreateUUIDFromDisplayID.restype = ctypes.c_void_p
    core.CFUUIDCreateString.restype = ctypes.c_void_p
    core.CFUUIDCreateString.argtypes = [ctypes.c_void_p] * 2
    core.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
    text = core.CFUUIDCreateString(None, color.CGDisplayCreateUUIDFromDisplayID(ids[index]))
    buffer = ctypes.create_string_buffer(64)
    core.CFStringGetCString(text, buffer, 64, 0x08000100)
    return buffer.value.decode()


def sources(target, kinds):
    """OBS inputs for this platform. Only the macOS set has been run for real."""
    app, whole = target.get("app"), target.get("whole_display")
    mic = target.get("mic") or "default"
    if MAC:
        display = mac_display(target.get("display", 0))
        scope = {"display_uuid": display, "application": app or ""}
        return {
            PICTURE: ("screen_capture", {**scope, "type": 0 if whole else 2, "hide_obs": True, "show_cursor": True}),
            SOUND: ("sck_audio_capture", {**scope, "type": 0 if whole else 1}),
            VOICE: ("coreaudio_input_capture", {"device_id": mic}),
        }
    if WINDOWS:
        return {
            PICTURE: ("monitor_capture", {"monitor": target.get("display", 0)}) if whole
            else ("window_capture", {"window": app, "method": 2}),
            SOUND: ("wasapi_output_capture", {"device_id": "default"}) if whole
            else ("wasapi_process_output_capture", {"window": app}),
            VOICE: ("wasapi_input_capture", {"device_id": mic}),
        }
    if "pipewire-screen-capture-source" in kinds and os.environ.get("WAYLAND_DISPLAY"):
        picture = ("pipewire-screen-capture-source", {})  # the desktop asks the tester to choose
    elif whole:
        picture = ("xshm_input", {"screen": target.get("display", 0)})
    else:
        picture = ("xcomposite_input", {"capture_window": app})
    return {
        PICTURE: picture,
        SOUND: ("pulse_output_capture", {"device_id": "default"}),
        VOICE: ("pulse_input_capture", {"device_id": mic}),
    }


# --- Recording ------------------------------------------------------------

def prepare(obs, target, folder, name):
    """Set up OBS in its own profile and scenes; return what to restore later."""
    if obs.call("GetRecordStatus")["outputActive"]:
        raise ObsError("OBS is already recording. Stop that recording first.")
    profiles, scenes = obs.call("GetProfileList"), obs.call("GetSceneCollectionList")
    before = {"profile": profiles["currentProfileName"], "scenes": scenes["currentSceneCollectionName"]}
    if before["scenes"] != NAME:
        if NAME in scenes["sceneCollections"]:
            obs.call("SetCurrentSceneCollection", sceneCollectionName=NAME)
        else:
            obs.call("CreateSceneCollection", sceneCollectionName=NAME)
    if NAME not in profiles["profiles"]:
        obs.call("CreateProfile", profileName=NAME)
    elif before["profile"] != NAME:
        obs.call("SetCurrentProfile", profileName=NAME)
    settle(obs)
    wanted = {
        ("Output", "Mode"): "Simple",
        ("Output", "FilenameFormatting"): name,
        ("SimpleOutput", "RecFormat2"): "hybrid_mp4",  # playable after a crash
        ("SimpleOutput", "RecEncoder"): "apple_h264" if MAC else "x264",
        ("SimpleOutput", "RecQuality"): "Small",  # OBS's name for high quality, medium size
        ("SimpleOutput", "RecTracks"): "7",  # tracks 1, 2 and 3
        ("SimpleOutput", "FilePath"): str(folder),
    }
    changed = False
    for (category, key), value in wanted.items():
        where = {"parameterCategory": category, "parameterName": key}
        if obs.call("GetProfileParameter", **where).get("parameterValue") != value:
            obs.call("SetProfileParameter", **where, parameterValue=value)
            changed = changed or key not in ("FilenameFormatting", "FilePath")
    if changed:  # OBS reads encoder and track settings only when it loads a profile
        other = next((p for p in obs.call("GetProfileList")["profiles"] if p != NAME), None)
        temporary = None if other else "Playtest temporary"
        if temporary:
            obs.call("CreateProfile", profileName=temporary)
        else:
            obs.call("SetCurrentProfile", profileName=other)
        settle(obs)
        obs.call("SetCurrentProfile", profileName=NAME)
        settle(obs)
        if temporary:
            obs.call("RemoveProfile", profileName=temporary)
    screens = obs.call("GetMonitorList")["monitors"]
    screen = screens[min(target.get("display", 0), len(screens) - 1)] if screens else {}
    width, height = 1920, 1080
    if screen.get("monitorWidth"):
        height = round(width * screen["monitorHeight"] / screen["monitorWidth"] / 2) * 2
    obs.call("SetVideoSettings", baseWidth=width, baseHeight=height, outputWidth=width,
             outputHeight=height, fpsNumerator=60, fpsDenominator=1)
    for special in filter(None, obs.call("GetSpecialInputs").values()):
        obs.call("SetInputMute", inputName=special, inputMuted=True)  # keeps the voice track clean
    for known in obs.call("GetInputList")["inputs"]:
        if known["inputName"] in TRACKS:
            obs.call("RemoveInput", inputName=known["inputName"])
    time.sleep(0.5)
    scene = obs.call("GetSceneList")["currentProgramSceneName"]
    kinds = obs.call("GetInputKindList")["inputKinds"]
    for label, (kind, settings) in sources(target, kinds).items():
        if kind not in kinds:
            raise ObsError(f"This OBS has no '{kind}' source, needed for {label}.")
        item = obs.call("CreateInput", sceneName=scene, inputName=label, inputKind=kind, inputSettings=settings)
        try:
            obs.call("SetInputAudioTracks", inputName=label,
                     inputAudioTracks={str(n): n in TRACKS[label] for n in range(1, 7)})
        except ObsError:
            if label != PICTURE:  # a picture source may have no sound to route
                raise
        if label == PICTURE:
            obs.call("SetSceneItemTransform", sceneName=scene, sceneItemId=item["sceneItemId"],
                     sceneItemTransform={"boundsType": "OBS_BOUNDS_SCALE_INNER", "positionX": 0, "positionY": 0,
                                         "boundsWidth": width, "boundsHeight": height})
    time.sleep(2)  # capture streams need a moment before the first picture
    return before


def settle(obs):
    """Wait for OBS to finish switching profile or scenes."""
    for _ in range(40):
        time.sleep(0.25)
        try:
            obs.call("GetSceneList")
            return
        except ObsError as error:
            if error.code is None:
                raise
    raise ObsError("OBS did not finish switching settings.")


def restore(obs, before):
    for request, field, value in (
        ("SetCurrentProfile", "profileName", before.get("profile")),
        ("SetCurrentSceneCollection", "sceneCollectionName", before.get("scenes")),
    ):
        if value and value != NAME:
            try:
                obs.call(request, **{field: value})
                settle(obs)
            except ObsError as error:
                print(f"Could not put back OBS {field} '{value}': {error}", file=sys.stderr)


def start(obs):
    obs.call("StartRecord")
    for _ in range(40):
        time.sleep(0.25)
        status = obs.call("GetRecordStatus")
        if status["outputActive"] and status["outputBytes"]:
            return
    raise ObsError("OBS did not start writing a recording.")


def finish(obs):
    """Stop and return once OBS has closed the file."""
    path = obs.call("StopRecord").get("outputPath")
    for _ in range(80):
        if not obs.call("GetRecordStatus")["outputActive"]:
            break
        time.sleep(0.25)
    return path


def meter(obs, seconds):
    """Loudest level (0 to 1) and share of silent readings for each input."""
    levels = collections.defaultdict(list)
    for event in obs.listen(seconds):
        for entry in event.get("eventData", {}).get("inputs", []):
            peaks = [channel[1] for channel in entry["inputLevelsMul"]]
            levels[entry["inputName"]].append(max(peaks, default=0))
    return {name: (max(values), values.count(0) / len(values)) for name, values in levels.items()}


def blank(obs):
    """True when the capture is one flat color, as after its window closes."""
    shot = obs.call("GetSourceScreenshot", sourceName=PICTURE, imageFormat="bmp",
                    imageWidth=160, imageHeight=100)["imageData"]
    return flat(base64.b64decode(shot.split(",", 1)[1]))


def flat(bitmap):
    start_at, = struct.unpack_from("<I", bitmap, 10)
    width, height = struct.unpack_from("<ii", bitmap, 18)
    size = struct.unpack_from("<H", bitmap, 28)[0] // 8
    stride = (width * size + 3) // 4 * 4
    rows = [bitmap[start_at + y * stride:start_at + y * stride + width * size] for y in range(abs(height))]
    if height > 0:
        rows.reverse()
    # Skip the top: macOS leaves the menu bar there after the app's window is gone.
    pixels = collections.Counter(
        row[x:x + size] for row in rows[abs(height) // 10:] for x in range(0, width * size, size)
    )
    return pixels.most_common(1)[0][1] / sum(pixels.values()) > 0.995  # leaves room for a cursor


# --- Watching -------------------------------------------------------------

def alive(pid):
    if WINDOWS:
        listing = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return str(pid) in listing.stdout
    # Signal 0 also succeeds for an exited process its parent hasn't collected (state Z).
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
    return bool(state) and not state.startswith("Z")


def warn(message):
    """Say it aloud: a tester in a full-screen game won't see a notification."""
    tell(message, alarm=True)


def tell(message, alarm=False):
    if MAC:
        commands = [["afplay", "/System/Library/Sounds/Sosumi.aiff"]] * alarm + [["say", message]]
    elif WINDOWS:
        speech = ("Add-Type -AssemblyName System.Speech; [console]::beep(880,400); "
                  "(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak($env:PLAYTEST_WARNING)")
        commands = [["powershell", "-NoProfile", "-Command", speech]]
    else:
        commands = [["spd-say", "--wait", message]]
    for command in commands:
        try:
            subprocess.run(command, timeout=20, check=False, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, env={**os.environ, "PLAYTEST_WARNING": message})
        except (OSError, subprocess.TimeoutExpired):
            print("\a", end="", flush=True)


class Watch:
    """Decide when a recording has gone wrong. Kept apart from OBS so it can be tested."""

    def __init__(self, mic_gated=False, clock=time.monotonic):
        self.mic_gated, self.clock = mic_gated, clock
        self.since, self.warned, self.size, self.grew = {}, {}, -1, clock()

    def problems(self, size, voice_peak, is_blank):
        now, found = self.clock(), []
        if size > self.size:
            self.size, self.grew = size, now
        states = {
            "file": (now - self.grew >= PATIENCE, "Recording problem. The file has stopped growing."),
            # A quiet person still leaves room noise. Exact zero means no signal, except on
            # microphones that cut silence themselves; the sound check finds those.
            "microphone": (self._held("microphone", voice_peak == 0 and not self.mic_gated, now),
                           "Recording problem. The microphone has no signal."),
            "picture": (self._held("picture", is_blank, now), "Recording problem. The picture is blank."),
        }
        for kind, (bad, message) in states.items():
            if not bad:
                if self.warned.pop(kind, None):
                    found.append((kind, "recovered", None))
                continue
            count, last = self.warned.get(kind, (0, None))
            if count == 0 or (count < 3 and now - last >= REPEAT):
                self.warned[kind] = (count + 1, now)
                found.append((kind, "failed" if count == 0 else "still failing", message))
        return found

    def _held(self, kind, bad, now):
        if not bad:
            self.since.pop(kind, None)
            return False
        return now - self.since.setdefault(kind, now) >= PATIENCE


def save(path, data):
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def watch(record_path, speak=warn, tell=tell):
    """Follow one recording until it ends. Runs detached from the agent."""
    record = json.loads(record_path.read_text(encoding="utf-8"))
    stop_file = record_path.with_suffix(".stop")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))  # losing the watcher leaves OBS recording
    record["watcher"] = os.getpid()
    save(record_path, record)
    began = time.time()
    state = Watch(record.get("mic_gated", False))

    def note(kind, what):
        record["events"].append({"at": round(time.time() - began, 1), "kind": kind, "what": what})
        save(record_path, record)

    def end(reason, path=None):
        record.update(ended=time.strftime("%Y-%m-%dT%H:%M:%S%z"), reason=reason,
                      watched_seconds=round(time.time() - began, 1))
        if path:
            record["file"] = Path(path).name
        save(record_path, record)

    lost = 0
    while True:
        try:
            with Obs(events=METERS) as obs:
                while True:
                    lost = 0
                    status = obs.call("GetRecordStatus")
                    closed = record.get("pid") and not alive(record["pid"])
                    if not status["outputActive"]:
                        asked = stop_file.exists()
                        end("stopped" if asked else "OBS stopped recording")
                        if not asked:
                            speak("Recording has stopped.")
                        restore(obs, record["before"])
                        return
                    if closed or stop_file.exists():
                        path = finish(obs)
                        end("app closed" if closed else "stopped", path)
                        tell("Recording saved.")
                        restore(obs, record["before"])
                        return
                    peak = meter(obs, 2).get(VOICE, (0, 1))[0]
                    for kind, what, message in state.problems(status["outputBytes"], peak, blank(obs)):
                        note(kind, what)
                        if message:
                            speak(message)
                    time.sleep(POLL - 2)
        except ObsError as error:
            lost += 1
            if lost == 1:
                note("recorder", f"not responding: {error}")
            if lost >= 3:
                end("recorder stopped responding")
                speak("Recording problem. O B S has stopped. Nothing is being recorded.")
                return
            time.sleep(3)


if __name__ == "__main__":
    watch(Path(sys.argv[1]))
