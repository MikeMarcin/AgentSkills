"""Offline checks for the acquire-audio helper; media checks run only with FFmpeg."""
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import audio_selection as sel  # noqa: E402

HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
METER = "0" * 64


def tone_wav(path, frames=4800, rate=48000, channels=1):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        samples = (int(8000 * math.sin(2 * math.pi * 440 * i / rate)) for i in range(frames))
        out.writeframes(b"".join(struct.pack("<h", s) * channels for s in samples))


def facts(path, sha, size, rate=48000, frames=4800, channels=1):
    return {"sha256": sha, "bytes": size, "format": "wav", "stream_count": 1,
            "codec": "pcm_s16le", "channels": channels, "layout": "mono",
            "sample_rate": rate, "frames": frames, "seconds": round(frames / rate, 6),
            "input_lufs": "-20.00", "true_peak_dbtp": "-10.00", "meter_build": METER}


class Fixture:
    """A Git checkout whose media blobs are LFS pointers and whose tree holds the bytes."""

    def __init__(self, base, media_root="audio", platform="roblox", rate=48000):
        self.root = base / "repo"
        self.media_root = media_root
        self.root.mkdir()
        self.git("init", "-q")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("config", "user.name", "Fixture")
        source = base / "tone.wav"
        tone_wav(source, rate=rate)
        self.bytes = source.read_bytes()
        digest = hashlib.sha256(self.bytes).hexdigest()
        self.source_rel = f"{media_root}/sources/{digest}.wav"
        note_rel = f"{media_root}/rights/sample-pack.md"
        note = b"Sample pack, CC0 1.0, retrieved 2026-12-01.\n"
        measured = facts(source, digest, len(self.bytes), rate=rate)
        row = {"path": self.source_rel, "sha256": digest, "bytes": len(self.bytes),
               "measurement": measured}
        self.record = {
            "cue": "ui.confirm", "version": 1, "platform": platform,
            "provider": "Sample provider / pack", "item": "pack/confirm.wav",
            "revision": "1.0", "toolchain": "fixture",
            "source": row, "delivery": copy.deepcopy(row), "recipe": {"kind": "identity"},
            "rights": {"raw_repo": "allowed", "platform_host": "allowed", "note": note_rel,
                       "note_sha256": hashlib.sha256(note).hexdigest()},
            "approval": {"verdict": "approved", "source_sha256": digest,
                         "heard_sha256": digest, "review_ref": "review 2026-12-01"},
        }
        self.record_rel = f"{media_root}/records/ui.confirm-v1.json"
        self.write(note_rel, note)
        self.commit()

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.root), *args], check=True,
                              capture_output=True).stdout

    def write(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def commit(self, pointer=None):
        digest = self.record["source"]["sha256"]
        pointer = pointer or (f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\n"
                              f"size {len(self.bytes)}\n").encode()
        self.write(self.source_rel, pointer)
        self.write(self.record_rel, json.dumps(self.record, indent=2).encode())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "selection")
        self.write(self.source_rel, self.bytes)  # The materialized LFS object.

    def verify(self, **kwargs):
        return sel.verify(self.root, self.record_rel, "HEAD", kwargs.get("media", False),
                          kwargs.get("rebuild", False), self.media_root)


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, fixture, fragment):
        with self.assertRaises(sel.SelectionError) as raised:
            fixture.verify()
        self.assertIn(fragment, str(raised.exception))

    def test_accepts_consistent_roblox_selection(self):
        result = Fixture(self.base).verify()
        self.assertEqual(result["platform"], "roblox")

    def test_custom_media_root(self):
        result = Fixture(self.base, media_root="game/sound").verify()
        self.assertEqual(result["cue"], "ui.confirm")

    def test_refuses_altered_bytes(self):
        fixture = Fixture(self.base)
        fixture.write(fixture.source_rel, fixture.bytes[:-2] + b"\x01\x02")
        self.refused(fixture, "materialized bytes")

    def test_refuses_pointer_disagreement(self):
        fixture = Fixture(self.base)
        fixture.git("reset", "-q", "--hard", "HEAD")
        fixture.commit(pointer=b"version https://git-lfs.github.com/spec/v1\noid sha256:" +
                       b"1" * 64 + b"\nsize 1\n")
        self.refused(fixture, "LFS pointer")

    def test_refuses_raw_media_blob(self):
        fixture = Fixture(self.base)
        fixture.commit(pointer=fixture.bytes)
        self.refused(fixture, "raw media")

    def test_refuses_rights_note_mismatch(self):
        fixture = Fixture(self.base)
        fixture.record["rights"]["note_sha256"] = "2" * 64
        fixture.commit()
        self.refused(fixture, "rights evidence")

    def test_refuses_uncleared_repository_grant(self):
        fixture = Fixture(self.base)
        fixture.record["rights"]["raw_repo"] = "pending"
        fixture.commit()
        self.refused(fixture, "repository rights")

    def test_refuses_unapproved_or_mismatched_verdict(self):
        fixture = Fixture(self.base)
        fixture.record["approval"]["heard_sha256"] = "3" * 64
        fixture.commit()
        self.refused(fixture, "approval")

    def test_refuses_missing_platform_field(self):
        fixture = Fixture(self.base)
        del fixture.record["platform"]
        fixture.commit()
        self.refused(fixture, "platform")

    def test_roblox_refuses_unallowed_hosting(self):
        fixture = Fixture(self.base)
        fixture.record["rights"]["platform_host"] = "pending"
        fixture.commit()
        self.refused(fixture, "platform hosting")

    def test_roblox_refuses_out_of_profile_delivery(self):
        fixture = Fixture(self.base, rate=96000)
        self.refused(fixture, "import profile")

    def test_null_platform_accepts_same_delivery(self):
        fixture = Fixture(self.base, platform=None, rate=96000)
        fixture.record["rights"]["platform_host"] = "pending"
        fixture.commit()
        self.assertIsNone(fixture.verify()["platform"])

    def test_refuses_escaping_media_root(self):
        fixture = Fixture(self.base)
        fixture.media_root = "../audio"
        self.refused(fixture, "media-root")


class RecipeTests(unittest.TestCase):
    def recipe(self, **change):
        base = {"kind": "pcm16-v1", "channels": 1, "start_frame": 0, "frames": 1000,
                "fade_in": 10, "fade_out": 10, "gain_millidb": -3000, "tool_build": "a" * 64}
        base.update(change)
        return base

    def test_accepts_identity_and_bounded_edit(self):
        sel.check_recipe({"kind": "identity"})
        sel.check_recipe(self.recipe())

    def test_refuses_out_of_bounds_edits(self):
        for change in ({"fade_in": 600, "fade_out": 600}, {"channels": 3},
                       {"gain_millidb": 20000}, {"frames": 0}, {"extra": 1}):
            with self.subTest(change=change), self.assertRaises(sel.SelectionError):
                sel.check_recipe(self.recipe(**change))


@unittest.skipUnless(HAS_FFMPEG, "FFmpeg and FFprobe are not installed")
class MediaTests(unittest.TestCase):
    def test_measure_and_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "tone.wav"
            tone_wav(source, frames=48000)
            measured = sel.measure(source)
            self.assertEqual((measured["frames"], measured["channels"], measured["sample_rate"]),
                             (48000, 1, 48000))
            recipe = {"kind": "pcm16-v1", "channels": 1, "start_frame": 0, "frames": 24000,
                      "fade_in": 24, "fade_out": 240, "gain_millidb": -3000,
                      "tool_build": measured["meter_build"]}
            out = Path(tmp) / "edit.wav"
            sel.render_new(source, recipe, out)
            self.assertEqual(sel.measure(out)["frames"], 24000)
            with self.assertRaises(sel.SelectionError):
                sel.render_new(source, recipe, out)  # Never replaces an existing selection.

    def test_verify_media_and_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(Path(tmp))
            real = sel.measure(fixture.root / fixture.source_rel)
            fixture.record["source"]["measurement"] = real
            fixture.record["delivery"] = copy.deepcopy(fixture.record["source"])
            fixture.commit()
            result = fixture.verify(media=True, rebuild=True)
            self.assertTrue(result["media_checked"] and result["rebuilt"])


if __name__ == "__main__":
    unittest.main()
