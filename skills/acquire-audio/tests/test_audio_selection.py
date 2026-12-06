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


def tone_wav(path, frames=4800, rate=48000, channels=1, hz=440, level=8000):
    with wave.open(str(path), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        samples = (int(level * math.sin(2 * math.pi * hz * i / rate)) for i in range(frames))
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


def pointer(digest, size):
    return f"version https://git-lfs.github.com/spec/v1\noid sha256:{digest}\nsize {size}\n".encode()


def layers_recipe(a, b, build="a" * 64, **change):
    """Three layers over two sources; source a is used twice, once pitched up."""
    layer = {"offset_frame": 0, "start_frame": 0, "frames": 2400, "rate_ppm": 1_000_000,
             "gain_millidb": 0, "fade_in": 24, "fade_out": 240, "highpass_hz": 0,
             "lowpass_hz": 0}
    recipe = {"kind": "layers-v1", "channels": 1, "frames": 4800, "gain_millidb": -6000,
              "tool_build": build, "layers": [
                  dict(layer, source=a),
                  dict(layer, source=a, offset_frame=2400, rate_ppm=1_122_462, lowpass_hz=8000),
                  dict(layer, source=b, offset_frame=1200, start_frame=96, highpass_hz=200,
                       gain_millidb=-3000)]}
    recipe.update(change)
    return recipe


class LayeredFixture:
    """A Git checkout holding a layers-v1 receipt; the tree holds the materialized LFS bytes."""

    def __init__(self, base, media=False):
        self.base = base
        self.root = base / "repo"
        self.root.mkdir()
        Fixture.git(self, "init", "-q")
        Fixture.git(self, "config", "user.email", "fixture@example.invalid")
        Fixture.git(self, "config", "user.name", "Fixture")
        self.objects = {}  # Repository path -> materialized bytes.
        rows = []
        for hz, item in ((440, "pack/low.wav"), (660, "pack/high.wav")):
            path = base / f"tone{hz}.wav"
            tone_wav(path, hz=hz)
            data = path.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            rel = f"audio/sources/{digest}.wav"
            self.objects[rel] = data
            measured = sel.measure(path) if media else facts(path, digest, len(data))
            rows.append({"path": rel, "sha256": digest, "bytes": len(data),
                         "measurement": measured, "provider": "Sample provider / pack",
                         "item": item, "revision": "1.0"})
        rows.sort(key=lambda row: row["sha256"])
        self.paths = {row["sha256"]: base / f"tone{440 if row['item'] == 'pack/low.wav' else 660}.wav"
                      for row in rows}
        self.used_twice = next(row["sha256"] for row in rows if row["item"] == "pack/low.wav")
        other = next(row["sha256"] for row in rows if row["item"] == "pack/high.wav")
        build = sel.version_signature("ffmpeg") if media else "a" * 64
        self.recipe = layers_recipe(self.used_twice, other, build)
        rendered = base / "render.wav"
        if media:
            sel.render(self.paths, self.recipe, rendered)
        else:
            tone_wav(rendered, hz=550)  # Stands in for the render; verify does not rebuild here.
        data = rendered.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        rel = f"audio/renders/{digest}.wav"
        self.objects[rel] = data
        measured = sel.measure(rendered) if media else facts(rendered, digest, len(data))
        delivery = {"path": rel, "sha256": digest, "bytes": len(data), "measurement": measured}
        note = b"Sample pack, CC0 1.0, and a team-owned synthesized stem, 2026-12-01.\n"
        self.record = {
            "cue": "ui.layered", "version": 1, "platform": "roblox",
            "provider": "Sample provider / pack", "item": "two layered tones", "revision": "1.0",
            "toolchain": "fixture", "sources": rows, "delivery": delivery, "recipe": self.recipe,
            "rights": {"raw_repo": "allowed", "platform_host": "allowed",
                       "note": "audio/rights/sample-pack.md",
                       "note_sha256": hashlib.sha256(note).hexdigest()},
            "approval": {"verdict": "approved", "source_sha256s": [row["sha256"] for row in rows],
                         "heard_sha256": digest, "review_ref": "review 2026-12-01"},
        }
        self.record_rel = "audio/records/ui.layered-v1.json"
        Fixture.write(self, "audio/rights/sample-pack.md", note)
        self.commit()

    git = Fixture.git
    write = Fixture.write

    def commit(self, pointers=None):
        for rel, data in self.objects.items():
            digest = rel.rsplit("/", 1)[1].split(".")[0]
            self.write(rel, (pointers or {}).get(rel) or pointer(digest, len(data)))
        self.write(self.record_rel, json.dumps(self.record, indent=2).encode())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "layered selection")
        self.materialize(self.root)

    def materialize(self, root):
        for rel, data in self.objects.items():  # What `git lfs pull` would place.
            (root / rel).write_bytes(data)

    def verify(self, root=None, **kwargs):
        return sel.verify(root or self.root, self.record_rel, "HEAD", kwargs.get("media", False),
                          kwargs.get("rebuild", False), "audio")


class LayeredRecipeTests(unittest.TestCase):
    def test_accepts_bounded_layers(self):
        sel.check_recipe(layers_recipe("1" * 64, "2" * 64))

    def test_refuses_out_of_bounds_layers(self):
        def layer_change(**change):
            recipe = layers_recipe("1" * 64, "2" * 64)
            recipe["layers"][1].update(change)
            return recipe
        cases = {
            "past output": layer_change(offset_frame=2401),
            "longer than output": layer_change(frames=4801),
            "fades": layer_change(fade_in=2000, fade_out=1000),
            "slow rate": layer_change(rate_ppm=249_999),
            "fast rate": layer_change(rate_ppm=4_000_001),
            "layer gain": layer_change(gain_millidb=18001),
            "filter range": layer_change(lowpass_hz=19),
            "filter order": layer_change(highpass_hz=9000),
            "bad source": layer_change(source="X" * 64),
            "extra field": layer_change(pan=0),
            "no layers": layers_recipe("1" * 64, "2" * 64, layers=[]),
            "too many": layers_recipe("1" * 64, "2" * 64, layers=[
                layers_recipe("1" * 64, "2" * 64)["layers"][0]] * 17),
            "master gain": layers_recipe("1" * 64, "2" * 64, gain_millidb=-60001),
            "output length": layers_recipe("1" * 64, "2" * 64, frames=48000 * 420),
            "channels": layers_recipe("1" * 64, "2" * 64, channels=3),
        }
        for name, recipe in cases.items():
            with self.subTest(name), self.assertRaises(sel.SelectionError):
                sel.check_recipe(recipe)


class LayeredVerifyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fixture = LayeredFixture(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def refused(self, fragment):
        with self.assertRaises(sel.SelectionError) as raised:
            self.fixture.verify()
        self.assertIn(fragment, str(raised.exception))

    def recommit(self, change):
        change(self.fixture.record)
        self.fixture.commit()

    def test_accepts_consistent_layered_selection(self):
        result = self.fixture.verify()
        self.assertEqual(result["source_sha256s"], self.fixture.record["approval"]["source_sha256s"])
        self.assertNotIn("source_sha256", result)

    def test_refuses_altered_source_bytes(self):
        rel = self.fixture.record["sources"][1]["path"]
        (self.fixture.root / rel).write_bytes(self.fixture.objects[rel][:-2] + b"\x01\x02")
        self.refused("materialized bytes")

    def test_refuses_source_pointer_disagreement(self):
        rel = self.fixture.record["sources"][0]["path"]
        self.fixture.commit(pointers={rel: pointer("1" * 64, 1)})
        self.refused("LFS pointer")

    def test_refuses_source_measurement_disagreement(self):
        self.recommit(lambda r: r["sources"][1]["measurement"].update(bytes=1))
        self.refused("measurement identity")

    def test_refuses_unlisted_layer_source(self):
        self.recommit(lambda r: r["recipe"]["layers"][0].update(source="4" * 64))
        self.refused("unlisted source")

    def test_refuses_unused_listed_source(self):
        twice = self.fixture.used_twice
        self.recommit(lambda r: [layer.update(source=twice) for layer in r["recipe"]["layers"]])
        self.refused("unused")

    def test_refuses_approval_source_list_mismatch(self):
        for change in (lambda a: a["source_sha256s"].reverse(),
                       lambda a: a["source_sha256s"].pop(),
                       lambda a: a.update(source_sha256=a["source_sha256s"][0])):
            with self.subTest(change=change):
                self.recommit(lambda r: change(r["approval"]))
                self.refused("approval does not cover these sources")
                self.fixture.record["approval"]["source_sha256s"] = sorted(
                    row["sha256"] for row in self.fixture.record["sources"])
                self.fixture.record["approval"].pop("source_sha256", None)

    def test_refuses_unsorted_or_duplicate_sources(self):
        self.recommit(lambda r: r["sources"].reverse())
        self.refused("sorted")

    def test_refuses_missing_source_provenance(self):
        self.recommit(lambda r: r["sources"][0].update(revision=" "))
        self.refused("source provenance")

    def test_refuses_layer_past_output(self):
        self.recommit(lambda r: r["recipe"]["layers"][2].update(offset_frame=2401))
        self.refused("offset_frame")

    def test_refuses_mixed_receipt_shapes(self):
        self.recommit(lambda r: r.update(source=r["sources"][0]))
        self.refused("not source")

    def test_single_source_kinds_refuse_sources_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = Fixture(Path(tmp))
            fixture.record["sources"] = [fixture.record["source"]]
            fixture.commit()
            with self.assertRaises(sel.SelectionError) as raised:
                fixture.verify()
            self.assertIn("only layers-v1", str(raised.exception))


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

    def test_layered_fresh_clone_media_and_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = LayeredFixture(Path(tmp), media=True)
            clone = Path(tmp) / "clone"
            subprocess.run(["git", "clone", "-q", str(fixture.root), str(clone)], check=True)
            fixture.materialize(clone)
            result = fixture.verify(clone, media=True, rebuild=True)
            self.assertEqual(len(result["source_sha256s"]), 2)
            self.assertTrue(result["media_checked"] and result["rebuilt"])
            self.assertEqual(result["delivery_sha256"], fixture.record["delivery"]["sha256"])

    def test_layered_refuses_media_or_rebuild_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixture = LayeredFixture(Path(tmp), media=True)
            fixture.record["sources"][0]["measurement"]["input_lufs"] = "-1.00"
            fixture.commit()
            with self.assertRaisesRegex(sel.SelectionError, "decoded facts"):
                fixture.verify(media=True)
            fixture.record["sources"][0]["measurement"] = sel.measure(
                fixture.paths[fixture.record["sources"][0]["sha256"]])
            fixture.record["recipe"]["layers"][2]["gain_millidb"] = -2000
            fixture.commit()
            with self.assertRaisesRegex(sel.SelectionError, "rebuilt delivery differs"):
                fixture.verify(rebuild=True)

    def test_layered_render_refusals(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            a = base / "a.wav"
            tone_wav(a, hz=440, level=16000)  # One source used by every layer.
            build = sel.version_signature("ffmpeg")
            digest = sel.sha256(a)
            loud = layers_recipe(digest, digest, build, gain_millidb=6000)
            for layer in loud["layers"]:
                layer.update(offset_frame=0, rate_ppm=1_000_000, highpass_hz=0, lowpass_hz=0)
            with self.assertRaisesRegex(sel.SelectionError, "full scale"):
                sel.render_new(sel.source_arg([a], loud), loud, base / "loud.wav")
            self.assertFalse((base / "loud.wav").exists())
            stale = layers_recipe(digest, digest, "b" * 64)
            with self.assertRaisesRegex(sel.SelectionError, "ffmpeg build"):
                sel.render_new(sel.source_arg([a], stale), stale, base / "stale.wav")
            past = layers_recipe(digest, digest, build)
            past["layers"][0]["start_frame"] = 4000
            with self.assertRaisesRegex(sel.SelectionError, "past end of its source"):
                sel.render_new(sel.source_arg([a], past), past, base / "past.wav")
            missing = layers_recipe(digest, "5" * 64, build)
            with self.assertRaisesRegex(sel.SelectionError, "exactly the sources"):
                sel.render_new(sel.source_arg([a], missing), missing, base / "missing.wav")

    def test_layered_render_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            low, high = base / "low.wav", base / "high.wav"
            tone_wav(low, hz=440)
            tone_wav(high, hz=660)
            recipe = layers_recipe(sel.sha256(low), sel.sha256(high), sel.version_signature("ffmpeg"))
            (base / "recipe.json").write_text(json.dumps(recipe))
            out = base / "out.wav"
            done = subprocess.run([sys.executable, "-B", str(SCRIPTS / "audio_selection.py"), "render",
                                   str(low), str(high), str(base / "recipe.json"), str(out)],
                                  capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(json.loads(done.stdout)["sha256"], sel.sha256(out))
            again = base / "again.wav"
            sel.render({sel.sha256(low): low, sel.sha256(high): high}, recipe, again)
            self.assertEqual(sel.sha256(again), sel.sha256(out))
            self.assertEqual(sel.measure(out)["frames"], 4800)


if __name__ == "__main__":
    unittest.main()
