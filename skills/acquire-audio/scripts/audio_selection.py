#!/usr/bin/env python3
"""Measure a recording, render a reviewed edit, or verify a repository-retained selection."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import wave


class SelectionError(ValueError):
    pass


DIGEST = re.compile(r"[0-9a-f]{64}")
CUE = re.compile(r"[a-z][a-z0-9]*(?:[.-][a-z0-9]+)*")
MEDIA_ROOT = re.compile(r"[a-z0-9][a-z0-9_.-]*(?:/[a-z0-9][a-z0-9_.-]*)*")
PLATFORMS = {None, "roblox"}


def demand(condition, message):
    if not condition:
        raise SelectionError(message)


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def run(args):
    done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True)
    demand(done.returncode == 0, f"{Path(args[0]).name} returned {done.returncode}")
    return done.stdout


def version_signature(program):
    return hashlib.sha256(run([program, "-version"])).hexdigest()


def measure(path):
    path = path.resolve(strict=True)
    probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                            "-of", "json", str(path)]))
    streams = [s for s in probe["streams"] if s["codec_type"] == "audio"]
    demand(streams, "recording has no audio stream")
    stream = streams[0]
    rate, channels = int(stream["sample_rate"]), int(stream["channels"])
    demand(rate > 0 and channels > 0, "invalid source stream")
    decode = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror",
              "-i", str(path), "-map", "0:a:0"]
    with subprocess.Popen(decode + ["-c:a", "pcm_s16le", "-f", "s16le", "pipe:1"],
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
        total = 0
        with proc.stdout as decoded:
            while data := decoded.read(1024 * 1024):
                total += len(data)
        demand(proc.wait() == 0, "full decode failed")
    frames, extra = divmod(total, 2 * channels)
    demand(frames > 0 and extra == 0, "empty or incomplete decoded frame")
    # loudnorm's input fields measure the original stream. Its output is discarded.
    scan = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(path),
                           "-map", "0:a:0", "-af", "loudnorm=print_format=json",
                           "-f", "null", "-"], capture_output=True)
    report = re.search(rb'(\{\s*"input_i".*?\})', scan.stderr, flags=re.S)
    demand(scan.returncode == 0 and report is not None, "loudness measurement failed")
    loudness = json.loads(report.group(1))
    return {
        "sha256": sha256(path), "bytes": path.stat().st_size,
        "format": probe["format"]["format_name"], "stream_count": len(probe["streams"]),
        "codec": stream["codec_name"], "channels": channels,
        "layout": stream.get("channel_layout", "unspecified"), "sample_rate": rate,
        "frames": frames, "seconds": round(frames / rate, 6),
        "input_lufs": loudness["input_i"], "true_peak_dbtp": loudness["input_tp"],
        "meter_build": version_signature("ffmpeg"),
    }


def exact_int(data, name, low, high):
    value = data.get(name)
    demand(type(value) is int and low <= value <= high, f"invalid {name}")
    return value


def check_recipe(recipe):
    if recipe == {"kind": "identity"}:
        return
    fields = {"kind", "channels", "start_frame", "frames", "fade_in", "fade_out",
              "gain_millidb", "tool_build"}
    demand(isinstance(recipe, dict) and set(recipe) == fields
           and recipe["kind"] == "pcm16-v1", "unsupported edit recipe")
    exact_int(recipe, "channels", 1, 2)
    exact_int(recipe, "start_frame", 0, 2**40)
    n = exact_int(recipe, "frames", 1, 48000 * 420 - 1)
    a = exact_int(recipe, "fade_in", 0, n)
    b = exact_int(recipe, "fade_out", 0, n)
    demand(a + b <= n, "fades exceed selection")
    exact_int(recipe, "gain_millidb", -60000, 18000)
    demand(DIGEST.fullmatch(recipe["tool_build"]), "invalid renderer build signature")


def render(source, recipe, dest):
    check_recipe(recipe)
    if recipe["kind"] == "identity":
        shutil.copyfile(source, dest)
        return
    n, start = recipe["frames"], recipe["start_frame"]
    layout = "mono" if recipe["channels"] == 1 else "stereo"
    filters = ["aresample=48000", f"aformat=channel_layouts={layout}",
               f"atrim=start_sample={start}:end_sample={start+n}", "asetpts=PTS-STARTPTS",
               "volume={:.3f}dB".format(recipe["gain_millidb"] / 1000)]
    if recipe["fade_in"]:
        filters.append("afade=t=in:ss=0:ns={}".format(recipe["fade_in"]))
    if recipe["fade_out"]:
        filters.append("afade=t=out:ss={}:ns={}".format(n - recipe["fade_out"], recipe["fade_out"]))
    run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-y", "-i", str(source.resolve()),
         "-map", "0:a:0", "-af", ",".join(filters), "-ar", "48000", "-ac", str(recipe["channels"]),
         "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
         "-c:a", "pcm_s16le", "-f", "wav", str(dest.resolve())])
    with wave.open(str(dest), "rb") as wav:
        demand(wav.getnframes() == n, "edit runs past end of source")


def render_new(source, recipe, destination):
    demand(not destination.exists(), "choose a fresh destination")
    if recipe.get("kind") != "identity":
        demand(version_signature("ffmpeg") == recipe.get("tool_build"),
               "record the ffmpeg build actually used for this new edit")
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        fresh = Path(tmp) / "render"
        render(source, recipe, fresh)
        os.link(fresh, destination)  # Atomic, no replacement of a concurrent selection.


def git(root, *args):
    return run(["git", "-C", str(root), *args])


def at_revision(root, revision, rel):
    return git(root, "show", f"{revision}:{rel}")


def clean_file(root, rel):
    path = root / rel
    demand(path.resolve(strict=True) == path and path.is_file(), "requires a regular in-tree file")
    return path


def check_object(root, rev, row, base):
    digest, size, rel = row["sha256"], row["bytes"], row["path"]
    demand(DIGEST.fullmatch(digest) and type(size) is int and size > 0, "bad size or digest")
    demand(re.fullmatch(rf"{re.escape(base)}/{digest}\.[a-z0-9]{{1,10}}", rel), "bad media path")
    # Check the Git blob size first, so accidental raw blobs aren't read into memory.
    spec = f"{rev}:{rel}"
    demand(int(git(root, "cat-file", "-s", spec)) < 1024, "Git contains raw media or an invalid pointer")
    pointer = at_revision(root, rev, rel).decode("ascii").splitlines()
    demand(pointer == ["version https://git-lfs.github.com/spec/v1", f"oid sha256:{digest}",
                       f"size {size}"], "LFS pointer disagrees with receipt")
    path = clean_file(root, rel)
    demand(path.stat().st_size == size and sha256(path) == digest,
           "materialized bytes missing or altered; fetch the selected LFS object")
    return path


def check_measurement(row):
    facts = row["measurement"]
    required = {"sha256", "bytes", "format", "stream_count", "codec", "channels",
                "layout", "sample_rate", "frames", "seconds", "input_lufs",
                "true_peak_dbtp", "meter_build"}
    demand(isinstance(facts, dict) and set(facts) == required, "incomplete measurement")
    demand(facts["sha256"] == row["sha256"] and facts["bytes"] == row["bytes"],
           "measurement identity mismatch")
    for key in ("stream_count", "channels", "sample_rate", "frames"):
        demand(type(facts[key]) is int and facts[key] > 0, "invalid measured " + key)
    demand(facts["seconds"] == round(facts["frames"] / facts["sample_rate"], 6)
           and DIGEST.fullmatch(facts["meter_build"]), "invalid duration or meter signature")


def roblox_upload(path, facts):
    """Roblox custom audio import profile recorded on 2026-11-28."""
    ext = path.suffix.lower()[1:]
    demand(ext in {"wav","ogg","mp3","flac"} and ext in facts["format"].split(","),
           "delivery container is outside the Studio import profile")
    demand(facts["bytes"] < 20_000_000 and facts["frames"] < 420 * facts["sample_rate"]
           and facts["sample_rate"] <= 48000 and facts["stream_count"] == 1,
           "delivery exceeds the import profile")
    demand(facts["channels"] in (1, 2) or (facts["channels"], facts["layout"]) in
           {(3, "3.0"), (6, "5.1"), (6, "5.1(side)")}, "unsupported delivery channel layout")


def verify(root, record_path, ref, media, rebuild, media_root="audio"):
    demand(MEDIA_ROOT.fullmatch(media_root) and ".." not in media_root.split("/"),
           "--media-root must be a relative path inside the repository")
    root = root.resolve(strict=True)
    demand(Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve() == root,
           "--repo must be the checkout root")
    rev = git(root, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()
    records = f"{media_root}/records/"
    demand(record_path.startswith(records) and
           re.fullmatch(r"[a-z][a-z0-9.-]*-v[1-9][0-9]*\.json", record_path[len(records):]),
           "provide a repository-relative selection record under the media root")
    record = json.loads(at_revision(root, rev, record_path))
    cue, v = record["cue"], record["version"]
    demand(CUE.fullmatch(cue) and type(v) is int and v > 0 and
           record_path == f"{records}{cue}-v{v}.json", "record identity mismatch")
    demand("platform" in record and record["platform"] in PLATFORMS,
           'record "platform" must be "roblox" or null')
    platform = record["platform"]
    rights = record["rights"]
    demand(rights["raw_repo"] == "allowed", "uncleared repository rights")
    if platform is not None:
        demand(rights.get("platform_host") == "allowed", "uncleared platform hosting rights")
    note = rights["note"]
    notes = f"{media_root}/rights/"
    demand(note.startswith(notes) and re.fullmatch(r"[a-z0-9][a-z0-9.-]*\.md", note[len(notes):]),
           "invalid rights note")
    note_bytes = at_revision(root, rev, note)
    demand(note_bytes.strip() and hashlib.sha256(note_bytes).hexdigest() == rights["note_sha256"],
           "rights evidence mismatch")
    source, delivery, approval = record["source"], record["delivery"], record["approval"]
    original = check_object(root, rev, source, f"{media_root}/sources")
    recipe = record["recipe"]
    check_recipe(recipe)
    if recipe["kind"] == "identity":
        demand(source == delivery, "identity edits reuse the complete source record")
        export = original
    else:
        export = check_object(root, rev, delivery, f"{media_root}/renders")
        demand(export.suffix == ".wav", "PCM recipe requires a WAV export")
    demand(approval["verdict"] == "approved" and approval["source_sha256"] == source["sha256"]
           and approval["heard_sha256"] == delivery["sha256"] and approval["review_ref"].strip(),
           "approval does not cover this source and delivery")
    demand(all(record[key].strip() for key in ("provider", "item", "revision", "toolchain")),
           "missing provenance")
    check_measurement(source)
    check_measurement(delivery)
    if platform == "roblox":
        roblox_upload(export, delivery["measurement"])
    if media:
        for path, entry in dict([(original, source), (export, delivery)]).items():
            actual = measure(path)
            expected = dict(entry["measurement"])
            # Build identity is provenance. The decoded and measured result is the check.
            actual.pop("meter_build")
            expected.pop("meter_build")
            demand(actual == expected, "decoded facts or metering differ; inspect the recorded build")
    if rebuild:
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp) / "rebuilt"
            render(original, recipe, out)
            demand(sha256(out) == delivery["sha256"], "rebuilt delivery differs; use recorded toolchain")
    return {"cue": cue, "revision": rev, "platform": platform, "source_sha256": source["sha256"],
            "delivery_sha256": delivery["sha256"], "media_checked": media, "rebuilt": rebuild}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    p = subs.add_parser("measure")
    p.add_argument("file", type=Path)
    p = subs.add_parser("render")
    p.add_argument("source", type=Path)
    p.add_argument("recipe", type=Path)
    p.add_argument("destination", type=Path)
    p = subs.add_parser("verify")
    p.add_argument("record")
    p.add_argument("--repo", type=Path, default=Path("."))
    p.add_argument("--ref", default="HEAD")
    p.add_argument("--media-root", default="audio")
    p.add_argument("--media", action="store_true")
    p.add_argument("--rebuild", action="store_true")
    args = parser.parse_args()
    if args.cmd == "measure":
        result = measure(args.file)
    elif args.cmd == "render":
        render_new(args.source, json.loads(args.recipe.read_text()), args.destination)
        result = {"sha256": sha256(args.destination), "bytes": args.destination.stat().st_size}
    else:
        result = verify(args.repo, args.record, args.ref, args.media, args.rebuild, args.media_root)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, wave.Error) as exc:
        print(f"Selection check failed: {exc}", file=sys.stderr)
        sys.exit(1)
