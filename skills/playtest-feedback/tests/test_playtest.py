import array
import base64
import contextlib
import hashlib
import json
import os
from pathlib import Path
import random
import socket
import struct
import sys
import tempfile
import threading
import unittest
from unittest import mock
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import capture
import obs
import playtest
import transcript

POSIX = unittest.skipIf(os.name == "nt", "uses shell stubs")


class FakeObs(threading.Thread):
    """Enough of an obs-websocket server to test the client and the setup order."""

    def __init__(self, password="secret", answers=None, drop_on=None):
        super().__init__(daemon=True)
        self.password, self.answers, self.drop_on, self.calls = password, answers or {}, drop_on, []
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.start()

    def run(self):
        while True:
            try:
                peer, _ = self.listener.accept()
            except OSError:
                return
            with peer, contextlib.suppress(OSError, struct.error):
                self.serve(peer)

    def serve(self, peer):
        data = b""
        while b"\r\n\r\n" not in data:
            data += peer.recv(4096)
        peer.sendall(b"HTTP/1.1 101 Switching Protocols\r\n\r\n")
        self.send(peer, {"op": 0, "d": {"authentication": {"salt": "s", "challenge": "c"}}})
        digest = lambda t: base64.b64encode(hashlib.sha256(t.encode()).digest()).decode()
        if self.read(peer)["d"]["authentication"] != digest(digest(self.password + "s") + "c"):
            peer.sendall(bytes([0x88, 2]) + struct.pack(">H", 4009))
            return
        self.send(peer, {"op": 2, "d": {}})
        while True:
            request = self.read(peer)["d"]
            name = request["requestType"]
            self.calls.append((name, request["requestData"]))
            if name == self.drop_on:
                return
            self.send(peer, {"op": 5, "d": {"eventType": "Noise", "eventData": {}}})
            answer = self.answers.get(name, {})
            good = answer is not None
            self.send(peer, {"op": 7, "d": {"requestId": request["requestId"], "responseData": answer,
                                            "requestStatus": {"result": good, "code": 100 if good else 600}}})

    @staticmethod
    def send(peer, message):
        body = json.dumps(message).encode()
        head = bytes([0x81, len(body)]) if len(body) < 126 else bytes([0x81, 126]) + struct.pack(">H", len(body))
        peer.sendall(head[:1])  # split, as a real network may
        peer.sendall(head[1:] + body)

    @staticmethod
    def read(peer):
        def take(size):
            data = b""
            while len(data) < size:
                more = peer.recv(size - len(data))
                if not more:
                    raise OSError("closed")
                data += more
            return data
        size = take(2)[1] & 127
        if size == 126:
            size, = struct.unpack(">H", take(2))
        key, body = take(4), take(size)
        return json.loads(bytes(b ^ key[i % 4] for i, b in enumerate(body)))


class ObsClient(unittest.TestCase):
    def test_calls_past_events_and_reports_refusals(self):
        server = FakeObs(answers={"GetVersion": {"obsVersion": "33" * 100}, "Bad": None})
        with obs.Obs(server.port, "secret") as client:
            self.assertEqual(client.call("GetVersion")["obsVersion"], "33" * 100)
            with self.assertRaises(obs.ObsError) as refused:
                client.call("Bad")
            self.assertEqual(refused.exception.code, 600)
            self.assertEqual(len(list(client.listen(0.05))), 2)

    def test_wrong_password_and_lost_connection(self):
        with self.assertRaises(obs.ObsError) as wrong:
            obs.Obs(FakeObs().port, "nope")
        self.assertEqual(wrong.exception.code, 4009)
        with obs.Obs(FakeObs(drop_on="GetRecordStatus").port, "secret") as client:
            with self.assertRaisesRegex(obs.ObsError, "Lost OBS"):
                client.call("GetRecordStatus")

    def test_nothing_listening(self):
        with socket.create_server(("127.0.0.1", 0)) as spare:
            port = spare.getsockname()[1]
        with self.assertRaisesRegex(obs.ObsError, "not answering"):
            obs.Obs(port, "")


class Recording(unittest.TestCase):
    def test_refuses_to_disturb_a_recording_in_progress(self):
        server = FakeObs(answers={"GetRecordStatus": {"outputActive": True}})
        with obs.Obs(server.port, "secret") as client, self.assertRaisesRegex(obs.ObsError, "already recording"):
            capture.prepare(client, {"app": "x"}, Path("x"), "part-1")
        self.assertEqual([name for name, _ in server.calls], ["GetRecordStatus"])

    def test_voice_and_app_are_kept_on_separate_tracks(self):
        server = FakeObs(answers={
            "GetRecordStatus": {"outputActive": False},
            "GetProfileList": {"currentProfileName": "Mine", "profiles": ["Mine", capture.NAME]},
            "GetSceneCollectionList": {"currentSceneCollectionName": "Streams", "sceneCollections": ["Streams"]},
            "GetMonitorList": {"monitors": [{"monitorWidth": 1728, "monitorHeight": 1117}]},
            "GetSceneList": {"currentProgramSceneName": "Scene"}, "GetSpecialInputs": {"mic1": "Mic/Aux", "mic2": None},
            "GetInputList": {"inputs": []}, "GetInputKindList": {"inputKinds": ["p", "s", "v"]},
            "CreateInput": {"sceneItemId": 1}})
        made = {capture.PICTURE: ("p", {}), capture.SOUND: ("s", {}), capture.VOICE: ("v", {})}
        with obs.Obs(server.port, "secret") as client, mock.patch.object(capture, "sources", return_value=made), \
                mock.patch.object(capture.time, "sleep"):
            before = capture.prepare(client, {"app": "x"}, Path("out"), "part-1")
        self.assertEqual(before, {"profile": "Mine", "scenes": "Streams"})
        tracks = {d["inputName"]: {int(n) for n, on in d["inputAudioTracks"].items() if on}
                  for name, d in server.calls if name == "SetInputAudioTracks"}
        self.assertEqual(tracks, {capture.VOICE: {1, 2}, capture.SOUND: {1, 3}, capture.PICTURE: set()})
        self.assertIn(("SetInputMute", {"inputName": "Mic/Aux", "inputMuted": True}), server.calls)

    def test_restoring_never_selects_our_own_setup(self):
        server = FakeObs()
        with obs.Obs(server.port, "secret") as client, mock.patch.object(capture.time, "sleep"):
            capture.restore(client, {"profile": "Mine", "scenes": capture.NAME})
        self.assertNotIn("SetCurrentSceneCollection", [name for name, _ in server.calls])

    def test_crash_marker_is_cleared_only_when_obs_is_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / ".sentinel"
            folder.mkdir()
            (folder / "run_old").touch()
            (folder / "run_full").write_text("not a marker")
            common = {"config_dir": mock.Mock(return_value=Path(temporary)), "Obs": mock.Mock(side_effect=obs.ObsError("no")),
                      "server_settings": mock.Mock(return_value={"enabled": True})}
            with mock.patch.multiple(capture, **common), mock.patch.object(capture.subprocess, "run"), \
                    mock.patch.object(capture.subprocess, "Popen"), mock.patch.object(capture.time, "sleep"):
                with mock.patch.object(capture, "obs_running", return_value=True), self.assertRaisesRegex(obs.ObsError, "not answering"):
                    capture.launch()
                self.assertTrue((folder / "run_old").exists())
                with mock.patch.object(capture, "obs_running", return_value=False), self.assertRaisesRegex(obs.ObsError, "30 seconds"):
                    capture.launch()
            self.assertEqual([p.name for p in folder.iterdir()], ["run_full"])


class Watching(unittest.TestCase):
    def follow(self, seconds, size=lambda t: t, voice=lambda t: 0.01, blank=lambda t: False, **options):
        now = [0]
        watch, found = capture.Watch(clock=lambda: now[0], **options), []
        for now[0] in range(0, seconds, capture.POLL):
            found += [(now[0], *p[:2]) for p in watch.problems(size(now[0]), voice(now[0]), blank(now[0]))]
        return found

    def test_a_quiet_tester_raises_nothing(self):
        self.assertEqual(self.follow(600, voice=lambda t: 0.0004), [])

    def test_each_failure_is_reported_within_a_minute(self):
        for name, signal in (("file", {"size": lambda t: min(t, 100)}), ("microphone", {"voice": lambda t: 0.01 * (t < 100)}),
                             ("picture", {"blank": lambda t: t >= 100})):
            at, kind, what = self.follow(300, **signal)[0]
            self.assertEqual((kind, what), (name, "failed"))
            self.assertLess(at - 100, 60)

    def test_short_dropouts_are_ignored_and_warnings_stop(self):
        self.assertEqual(self.follow(300, blank=lambda t: 100 <= t < 110), [])
        self.assertEqual(len(self.follow(3600, blank=lambda t: True)), 3)
        self.assertEqual(self.follow(300, blank=lambda t: t < 100)[-1][2], "recovered")

    def test_a_microphone_that_cuts_silence_is_not_called_dead(self):
        self.assertEqual(self.follow(600, voice=lambda t: 0, mic_gated=True), [])

    def test_blank_ignores_the_menu_bar_and_cursor(self):
        def bitmap(paint):
            width, height = 160, 100
            body = b"".join(paint(x, y) for y in range(height - 1, -1, -1) for x in range(width))
            return b"BM" + struct.pack("<IIIIiiHH", 0, 0, 54, 40, width, height, 1, 24) + bytes(24) + body
        black, white = b"\0\0\0", b"\xff" * 3
        self.assertTrue(capture.flat(bitmap(lambda x, y: white if y < 5 or (x < 5 and y == 50) else black)))
        self.assertFalse(capture.flat(bitmap(lambda x, y: white if 40 < y < 60 else black)))

    def test_losing_obs_ends_the_recording_with_a_warning(self):
        with tempfile.TemporaryDirectory() as temporary:
            path, spoken = Path(temporary) / "part-1.json", []
            capture.save(path, {"events": [], "before": {}})
            with mock.patch.object(capture, "Obs", side_effect=obs.ObsError("gone")), \
                    mock.patch.object(capture.time, "sleep"), mock.patch.object(capture.signal, "signal"):
                capture.watch(path, spoken.append)
            self.assertEqual(json.loads(path.read_text())["reason"], "recorder stopped responding")
            self.assertEqual(len(spoken), 1)


    @POSIX
    def test_an_exited_app_is_closed_even_before_its_parent_collects_it(self):
        app = capture.subprocess.Popen(["sleep", "30"])
        self.assertTrue(capture.alive(app.pid))
        app.kill()
        for _ in range(50):
            if not capture.alive(app.pid):
                break
            capture.time.sleep(0.05)
        self.assertFalse(capture.alive(app.pid))
        app.wait()


class Transcripts(unittest.TestCase):
    def test_remarks_far_apart_stay_apart(self):
        self.assertEqual(transcript.utterances([(12, 14), (14.5, 15), (40, 44)], [0] * 600, 60),
                         [(11.4, 15.2), (39.4, 44.2)])

    def test_long_speech_is_split_at_its_quietest_moment(self):
        levels = [0.5] * 700
        levels[200] = 0
        pieces = transcript.utterances([(1, 60)], levels, 70)
        self.assertEqual(pieces[0][1], 20)
        self.assertTrue(all(b - a <= transcript.LONGEST for a, b in pieces))
        self.assertTrue(all(a[1] == b[0] for a, b in zip(pieces, pieces[1:])))

    def test_left_out_parts_are_never_transcribed(self):
        self.assertEqual(transcript.utterances([(10, 20)], [0] * 300, 30, [(12, 15)]), [(9.4, 12), (15, 20.2)])

    def test_a_missed_mutter_is_listed(self):
        levels = [0.001] * 300
        levels[100:104] = [0.2] * 4
        levels[200:204] = [0.2] * 4
        self.assertEqual(transcript.unheard(levels, [(19, 21)]), [(10.0, 10.4)])

    def test_rejected_but_audible_stretches_get_a_second_look(self):
        levels = [0.03] * 300 + [0.001] * 300
        self.assertEqual(transcript.second_look(levels, [(5, 10), (18, 30)], 60, [(0, 3)]),
                         [(3, 5), (10, 16), (15, 18)])

    def test_app_sound_in_the_microphone_is_measured(self):
        noise = random.Random(1)
        app = array.array("h", (noise.randint(-9000, 9000) for _ in range(transcript.RATE * 2)))
        voice = array.array("h", (noise.randint(-900, 900) for _ in app))
        self.assertLess(transcript.leak(voice, app), 0.1)
        for i in range(800, len(app)):
            voice[i] += app[i - 800] // 20
        self.assertGreater(transcript.leak(voice, app), 0.3)

    def test_terms_that_do_not_fit_are_named(self):
        text, used, unused = transcript.prompt([f"Term{i:03}" for i in range(100)])
        self.assertLessEqual(len(text), transcript.PROMPT_LIMIT)
        self.assertEqual(len(used) + len(unused), 100)
        self.assertEqual(unused[-1], "Term099")
        self.assertEqual(transcript.prompt([])[0], "")

    def test_doubtful_words_are_marked(self):
        tokens = [("[_BEG_]", 1), (" The", 0.9), (" Ember", 0.9), ("wick", 0.2), (" glows", 0.9), (".", 0.1)]
        plain, marked, _ = transcript.words([{"tokens": [{"text": t, "p": p} for t, p in tokens]}])
        self.assertEqual((plain, marked), ("The Emberwick glows.", "The Emberwick[?] glows."))

    def test_app_dialogue_in_the_microphone_is_flagged(self):
        voice = [{"start": 5, "end": 8, "text": "The ferry leaves at midnight."}, {"start": 6, "end": 7, "text": "Huh?"},
                 {"start": 60, "end": 63, "text": "The ferry leaves at midnight."}]
        transcript.mark_app_speech(voice, [{"start": 4, "end": 8, "text": "The ferry leaves at midnight"}])
        self.assertEqual([p["maybe_app"] for p in voice], [True, False, False])

    @POSIX
    def test_an_interrupted_transcription_resumes(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            (folder / "bin").mkdir()
            runs = folder / "runs"
            (folder / "bin/whisper-vad-speech-segments").write_text(
                "#!/bin/sh\necho 'Speech segment 0: start = 100.00, end = 200.00'\n"
                "echo 'Speech segment 1: start = 600.00, end = 700.00'\n")
            (folder / "bin/whisper-cli").write_text(
                "#!/bin/sh\n[ -e $(dirname $0)/../broken ] && exit 1\nwhile [ $# -gt 0 ]; do if [ \"$1\" = -f ]; then shift\n"
                f"echo x >> {runs}\n"
                "echo '{\"transcription\":[{\"tokens\":[{\"text\":\" Hello there\",\"p\":0.9}]}]}' > \"$1.json\"\nfi; shift; done\n")
            (folder / "bin/ffmpeg").write_text("#!/bin/sh\nfor last; do :; done\ncp \"$5\" \"$last\"\n")
            for tool in (folder / "bin").iterdir():
                tool.chmod(0o755)
            wav = folder / "part-1-voice.wav"
            with wave.open(str(wav), "wb") as out:
                out.setparams((1, 2, transcript.RATE, 0, "NONE", ""))
                out.writeframes(array.array("h", [3] * transcript.RATE * 10).tobytes())

            def go():
                return transcript.transcribe(wav, folder / "work", Path("m.bin"), Path("v.bin"), progress=lambda _: None)
            with mock.patch.dict(os.environ, PATH=f"{folder / 'bin'}:{os.environ['PATH']}"):
                (folder / "broken").touch()
                passages, gaps = go()
                self.assertEqual((passages, [g["what"] for g in gaps]), ([], ["could not be transcribed"] * 2))
                (folder / "broken").unlink()
                passages, gaps = go()
                self.assertEqual([(p["start"], p["text"]) for p in passages], [(0.4, "Hello there"), (5.4, "Hello there")])
                self.assertEqual(gaps, [])
                go()
            self.assertEqual(len(runs.read_text().split()), 2)


class Settings(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.project = self.root / "game"
        (self.project / playtest.CONFIG).mkdir(parents=True)
        patch = mock.patch.dict(os.environ, PLAYTEST_HOME=str(self.root / "home"))
        patch.start()
        self.addCleanup(patch.stop)

    def settings(self, text):
        (self.project / playtest.CONFIG / "project.json").write_text(text)
        return playtest.project_settings(self.project)

    def test_no_settings_is_fine(self):
        found, problems, rules = playtest.project_settings(self.project)
        self.assertEqual((found["terms"], problems, rules), ([], [], None))

    def test_terms_and_glossaries_combine(self):
        (self.project / "words.md").write_text(
            "# Words\n\n- **Emberwick**: a lamp\n* Kestrel Bay — a town\n| Term | Meaning |\n|---|---|\n| Oda | lead |\n"
            "Tarn: a lake\nThis line explains the list.\n")
        found, problems, _ = self.settings('{"terms": ["Oda", "Vesper"], "glossaries": ["words.md"]}')
        self.assertEqual((found["terms"], problems), (["Oda", "Vesper", "Emberwick", "Kestrel Bay", "Tarn"], []))

    def test_bad_settings_stop_a_session_before_it_starts(self):
        for text, expected in (("{", "cannot be read"), ('{"term": []}', "unknown setting"), ('{"terms": "x"}', "wrong type"),
                               ('{"glossaries": ["gone.md"]}', "gone.md")):
            self.assertIn(expected, " ".join(self.settings(text)[1]))
        arguments = playtest.parser().parse_args(["new", "--project", str(self.project), "--name", "A", "--app", "x"])
        with self.assertRaisesRegex(playtest.PlaytestError, "gone.md"):
            playtest.new(arguments)
        self.assertFalse((self.root / "home/sessions").exists())

    def test_recordings_stay_out_of_the_project(self):
        arguments = playtest.parser().parse_args(["new", "--project", str(self.project), "--name", "A", "--app", "x"])
        with mock.patch.dict(os.environ, PLAYTEST_HOME=str(self.project / "tests")):
            with self.assertRaisesRegex(playtest.PlaytestError, "inside the project"):
                playtest.new(arguments)


class Review(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()
        for name in ("recording", "cards"):
            (self.folder / name).mkdir()
        capture.save(self.folder / "session.json", {
            "name": "Lamps", "build": "b1", "left_out": [], "settings_problems": [], "check": None,
            "target": {"app": "x"}, "settings": {"terms": [], "language": "en"}})
        capture.save(self.folder / "recording/part-1.json", {
            "started": "2026-01-01T10:00:00+0000", "ended": "x", "reason": "app closed", "file": "part-1.mp4",
            "seconds": 300, "watched_seconds": 301, "events": []})

        def passage(ident, start, text, **more):
            return {"id": ident, "who": "app" if ident[0] == "a" else "voice", "part": 1, "start": start, "end": start + 3,
                    "text": text, "marked": text, "unsure": False, "maybe_app": False, **more}
        capture.save(self.folder / "transcript.json", {"made_with": "test", "parts": [1], "terms_that_did_not_fit": [], "gaps": [
            {"part": 1, "start": 250, "end": 251, "what": "speech with no clear words"}], "passages": [
            passage("v1", 10, "Testing, testing."), passage("a1", 50, "The ferry leaves at midnight."),
            passage("v2", 51, "The ferry leaves at midnight.", maybe_app=True),
            passage("v3", 192, "Is this lever broken?"),
            passage("v4", 220, "Oh, it's only at night. It should say that. Maybe make it glow."),
            passage("v5", 260, "mumble lamp", unsure=True)]})
        (self.folder / "cards/lever.md").write_text("# Say the lever works at night\n")
        self.notes = {"notes": [
            {"id": "n1", "at": "3:12", "passages": ["v3-v4"], "basis": "said", "text": "Nothing says it only works at night.",
             "quote": "It should say that.", "suggestion": "maybe make it glow", "outcome": "card", "card": "cards/lever.md"},
            {"id": "n2", "at": "4:20", "passages": ["v5"], "basis": "inferred", "text": "Unclear remark about a lamp.",
             "outcome": "question"}],
            "not_feedback": ["v1"], "picture": [{"from": "0:00", "to": "4:00", "every": 10}]}

    def run_command(self, *words):
        arguments = playtest.parser().parse_args([words[0], str(self.folder), *words[1:]])
        return arguments.run(arguments)

    def problems(self, **change):
        self.notes["notes"][0].update(change)
        capture.save(self.folder / "notes.json", self.notes)
        return self.run_command("check-notes")["problems"]

    def test_complete_notes_report_their_gaps(self):
        self.assertEqual(self.problems(), [])
        text = (self.folder / "notes.md").read_text()
        for expected in ("speech with no clear words", "4:00 to 5:00: picture not reviewed", "not a requirement", "Build: b1"):
            self.assertIn(expected, text)
        self.assertNotIn("unfinished", text)

    def test_a_forgotten_remark_leaves_the_review_unfinished(self):
        self.notes["not_feedback"] = []
        self.assertIn("v1", self.problems()[0])
        self.assertIn("unfinished", (self.folder / "notes.md").read_text())
        self.assertIn("notes.json", self.run_command("status")["next"])

    def test_invented_or_borrowed_words_are_refused(self):
        self.assertTrue(self.problems(quote="This is terrible"))
        self.assertTrue(self.problems(quote="The ferry leaves at midnight", passages=["v2", "v3-v4"]))
        self.assertTrue(self.problems(quote=None, suggestion="Add a tutorial"))
        self.assertTrue(self.problems(suggestion=None, passages=[], basis="said"))
        self.assertEqual(self.problems(quote="I meant the timing", passages=["v3-v4"], basis="answered"), [])

    def test_a_correction_keeps_the_original(self):
        self.run_command("correct", "v5", "Dim the lamp")
        text = (self.folder / "transcript.md").read_text()
        self.assertIn("~~mumble lamp~~ → Dim the lamp", text)
        self.assertIn("mumble lamp", (self.folder / "transcript.json").read_text())

    def test_cards_hide_local_paths_and_admit_doubt(self):
        card = self.folder / "cards/lever.md"
        card.write_text(f"See {self.folder}/recording/part-1.mp4")
        self.assertIn("path on this machine", self.problems()[0])
        card.write_text("# Lamp\n")
        self.notes["notes"][1].update(outcome="card", card="cards/lever.md")
        self.assertIn("unclear", self.problems()[0])
        card.write_text("# Lamp\nThe tester's words were unclear here.\n")
        self.assertEqual(self.problems(), [])

    def test_left_out_parts_disappear_from_what_is_read(self):
        self.run_command("exclude", "3:10", "3:20")
        text = (self.folder / "transcript.md").read_text()
        self.assertNotIn("lever broken", text)
        self.assertIn("left out [3:10 to 3:20]", text)
        self.assertIn("v3", self.problems()[0])
        with self.assertRaisesRegex(playtest.PlaytestError, "left out"):
            self.run_command("stills", "--at", "3:15")

    def test_only_approved_cards_can_be_filed_once_and_unchanged(self):
        (self.folder / "cards/other.md").write_text("# Other\n")
        self.notes["notes"].append({"id": "n3", "at": "3:12", "passages": ["v3"], "basis": "said", "text": "x",
                                    "outcome": "card", "card": "cards/other.md"})
        self.assertEqual(self.problems(), [])
        with self.assertRaisesRegex(playtest.PlaytestError, "hasn't approved"):
            self.run_command("filed", "lever.md", "CARD-1")
        result = self.run_command("approve", "--all-except", "other.md")
        self.assertEqual((len(result["file_these"]), result["left_as_drafts"]), (1, ["other.md"]))
        (self.folder / "cards/lever.md").write_text("# Reworded\n")
        again = self.run_command("approve")
        self.assertEqual(again["file_these"], result["file_these"])
        self.assertIn("night", Path(again["file_these"][0]).read_text())
        self.run_command("filed", "lever.md", "CARD-1")
        self.assertEqual(self.run_command("approve", "--card", "lever.md")["file_these"], [])
        with self.assertRaisesRegex(playtest.PlaytestError, "already filed"):
            self.run_command("filed", "lever.md", "CARD-2")
        self.run_command("check-notes")
        self.assertIn("reworded after it was approved", (self.folder / "notes.md").read_text())

    def test_recording_waits_for_a_good_check(self):
        (self.folder / "recording/part-1.json").unlink()
        with self.assertRaisesRegex(playtest.PlaytestError, "Run check first"):
            self.run_command("record")
        folder, session = playtest.load(self.folder)
        session["check"] = {"problems": ["No voice was recorded."], "mic_gated": False}
        capture.save(folder / "session.json", session)
        with self.assertRaisesRegex(playtest.PlaytestError, "No voice"):
            self.run_command("record")

    def test_times(self):
        self.assertEqual([playtest.moment(t) for t in ("3:12", "1:03:12", "2/0:05")], [(1, 192), (1, 3792), (2, 5)])
        self.assertEqual([playtest.clock(3792), playtest.clock(5, 2, True)], ["1:03:12", "2/0:05"])
        with self.assertRaises(playtest.PlaytestError):
            playtest.moment("soon")

    def test_our_own_obs_setup_is_never_remembered_as_the_testers(self):
        playtest.remember(self.folder, {"profile": "Mine", "scenes": "Streams"})
        before = {"profile": capture.NAME, "scenes": capture.NAME}
        playtest.remember(self.folder, before)
        self.assertEqual(before, {"profile": "Mine", "scenes": "Streams"})


if __name__ == "__main__":
    unittest.main()
