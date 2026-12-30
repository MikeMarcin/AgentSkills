"""Picture comparison: its format and checks through the public CLI, its
arithmetic in node, and the real page in a browser.

Set REVIEW_TEST_BROWSER to a Chrome, Chromium or Edge executable for the last.
"""
import base64
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

PACKAGE = Path(__file__).resolve().parents[1]
SCRIPT = PACKAGE / "scripts" / "attended_review.py"
BROWSER = os.environ.get("REVIEW_TEST_BROWSER")
EARLIER = "27f8bbd9ffae62086ac875c2304027cd85c3cc62"  # The last helper without comparisons.
WIDTH, HEIGHT = 300, 200


def png(rows):
    """Encode rows of RGB bytes as an inline PNG."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    body = zlib.compress(b"".join(b"\0" + row for row in rows), 1)
    raw = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", len(rows[0]) // 3, len(rows), 8, 2, 0, 0, 0))
           + chunk(b"IDAT", body) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(raw).decode()


def scene():
    """A soft gradient, the same with one changed block and faint noise, and a bright render."""
    before = [[(60 + x // 8, 70 + y // 8, 90) for x in range(WIDTH)] for y in range(HEIGHT)]
    after = [list(row) for row in before]
    for y in range(80, 120):
        for x in range(130, 170):
            after[y][x] = (before[y][x][0] + (60 if x < 155 else 30), before[y][x][1] + 20, 90)
    for x in range(20):  # Within the default tolerance, so never counted as changed.
        after[5][x] = tuple(value + 2 for value in after[5][x])
    render = [[(200, 190, 170)] * WIDTH for _ in range(HEIGHT)]
    return before, after, render


def encoded(picture):
    return png([bytes(value for pixel in row for value in pixel) for row in picture])


def expected(before, after):
    """Count the change without any of the viewer's code."""
    sizes = [max(abs(a - b) for a, b in zip(old, new)) for rows in zip(before, after) for old, new in zip(*rows)]
    return {"total": len(sizes), "changed": sum(size > 3 for size in sizes), "largest": max(sizes)}


def question(pictures, **values):
    return {"id": "shader", "kind": "build", "title": "Is the new shadow as good?", "revision": "fixture-1",
            "criteria": ["The shadow edge stays soft."], "launch": {"command": "true"},
            "compare": [{"url": url, "label": label} for label, url in pictures], **values}


class CompareTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name)
        self.root = self.base / "checkout"
        self.root.mkdir()
        self.env = {**os.environ, "ATTENDED_REVIEW_HUB_CONFIG": str(self.base / "absent.json"), "PYTHONDONTWRITEBYTECODE": "1"}

    def args(self, *args):
        return [sys.executable, "-B", str(SCRIPT), "--repo-root", str(self.root), "--registry", str(self.base / "registry"), *args]

    def cli(self, *args, code=0):
        trial = subprocess.run(self.args(*args), capture_output=True, text=True, timeout=60, env=self.env)
        self.assertEqual(trial.returncode, code, trial.stderr)
        return json.loads(trial.stdout) if trial.stdout else trial.stderr

    def manifest(self, *candidates, version=3):
        path = self.base / "manifest.json"
        path.write_text(json.dumps({"schema_version": version, "candidates": list(candidates)}))
        return str(path)

    def flat(self, width=8, height=6, shade=40):
        return png([bytes((shade, shade, shade)) * width] * height)

    def saved(self):
        return (self.root / ".mask/attended-review/session.sqlite3").exists()

    def test_two_to_six_pictures_are_admitted_and_bound(self):
        fingerprints = set()
        for count in (2, 6):
            item = question([(f"Shot {n}", self.flat(shade=n)) for n in range(count)], id=f"shots-{count}")
            self.assertEqual(self.cli("check", "--manifest", self.manifest(item))["violations"], [])
        for shade in (1, 2):
            item = question([("Before", self.flat()), ("After", self.flat(shade=shade))])
            fingerprints.add(self.cli("init", "--manifest", self.manifest(item))["candidates"][0]["fingerprint"])
        self.assertEqual(len(fingerprints), 2, "a changed picture is a new candidate")

    def test_other_counts_sizes_and_formats_are_refused_before_saving(self):
        pair = [("Before", self.flat()), ("After", self.flat())]
        for item in (question(pair[:1]), question(pair * 4)):
            self.assertIn("two to six", self.cli("init", "--manifest", self.manifest(item), code=1))
        uneven = question([("Before", self.flat()), ("After", self.flat(width=9))])
        self.assertIn("8×6, 9×6", json.loads(self.cli("init", "--manifest", self.manifest(uneven), code=1))["error"])
        uneven["waivers"] = {"compare-size": "The crop is close."}
        self.assertIn("not a waivable rule", self.cli("init", "--manifest", self.manifest(uneven), code=1))
        remote = question([("Before", self.flat()), ("After", "https://pictures.example/after.png")])
        self.assertIn("inline", self.cli("init", "--manifest", self.manifest(remote), code=1))
        self.cli("init", "--manifest", self.manifest(question(pair), version=2), code=1)
        self.assertFalse(self.saved())

    def test_jpeg_sizes_are_read(self):
        def jpeg(width, height):
            segments = b"\xff\xe0" + struct.pack(">H", 16) + bytes(14) + b"\xff\xff\xc2" + struct.pack(">HBHHB", 17, 8, height, width, 3) + bytes(9)
            return "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8" + segments).decode()
        self.assertEqual(self.cli("check", "--manifest", self.manifest(question([("Before", self.flat()), ("After", jpeg(8, 6))])))["violations"], [])
        process = subprocess.run(self.args("check", "--manifest", self.manifest(question([("Before", self.flat()), ("After", jpeg(6, 8))]))),
                                 capture_output=True, text=True, timeout=60, env=self.env)
        self.assertEqual([entry["rule"] for entry in json.loads(process.stdout)["violations"]], ["compare-size"])

    def test_design_options_can_be_shown_as_a_comparison(self):
        item = question([("Soft edge", self.flat()), ("Hard edge", self.flat())], kind="design", options=["Soft", "Hard"])
        del item["launch"]
        rules = lambda: [entry["rule"] for entry in json.loads(subprocess.run(  # noqa: E731
            self.args("check", "--manifest", self.manifest(item)), capture_output=True, text=True, env=self.env).stdout)["violations"]]
        self.assertEqual(rules(), ["design-option-image"] * 2)
        for picture, option in zip(item["compare"], item["options"]):
            picture["option"] = option
        self.assertEqual(rules(), [])

    def test_only_a_comparison_needs_the_newer_helper(self):
        plain = question([], now=[{"url": self.flat(), "label": "Now"}], reference="none")
        del plain["compare"]
        self.assertEqual(self.cli("init", "--manifest", self.manifest(plain))["schema_version"], 3)
        pair = question([("Before", self.flat()), ("After", self.flat())], id="pair")
        self.assertEqual(self.cli("init", "--manifest", self.manifest(pair))["schema_version"], 4)
        self.assertEqual(self.cli("status")["schema_version"], 4)
        self.assertEqual(self.cli("init", "--manifest", self.manifest(plain))["schema_version"], 4, "never lowered")

    def test_an_earlier_helper_refuses_a_comparison_instead_of_hiding_it(self):
        repository = PACKAGE.parents[1]
        if subprocess.run(["git", "-C", str(repository), "cat-file", "-e", EARLIER + "^{commit}"], capture_output=True).returncode:
            self.skipTest("needs the repository history")
        earlier = self.base / "earlier"
        for name in ("scripts/attended_review.py", "scripts/review_store.py", "scripts/hosted_review.py", "assets/review.html"):
            (earlier / name).parent.mkdir(parents=True, exist_ok=True)
            (earlier / name).write_bytes(subprocess.check_output(["git", "-C", str(repository), "show", f"{EARLIER}:skills/attended-review/{name}"]))

        def old(*args):
            command = self.args(*args)
            command[2] = str(earlier / "scripts/attended_review.py")
            return subprocess.run(command, capture_output=True, text=True, timeout=60, env=self.env)

        plain = {**question([]), "now": [{"url": self.flat(), "label": "Now"}], "reference": "none", "id": "plain"}
        del plain["compare"]
        self.cli("init", "--manifest", self.manifest(plain))
        self.assertEqual(old("status").returncode, 0, "an ordinary session stays readable")
        self.cli("init", "--manifest", self.manifest(question([("Before", self.flat()), ("After", self.flat())])))
        for args in (("status",), ("html", "--output", str(self.base / "old.html")), ("prepare",)):
            self.assertIn("Unsupported", old(*args).stderr)
        self.assertFalse((self.base / "old.html").exists())
        self.assertEqual(len(self.cli("status")["candidates"]), 2)

    @unittest.skipUnless(shutil.which("node"), "node is needed")
    def test_viewer_arithmetic(self):
        program = """
const assert = require("node:assert/strict"), viewer = require(process.argv[1]);
const width = 4000, height = 30, grey = () => new Uint8ClampedArray(width * height * 4).fill(100);
const left = grey(), right = grey();
right[(12 * width + 3001) * 4 + 1] = 160;              // One strong pixel, green only.
right[(20 * width + 40) * 4] = 103;                     // At the tolerance.
const { size, counts } = viewer.difference(left, right);
assert.deepEqual([viewer.above(counts, 3), viewer.above(counts, 2), viewer.largest(counts)], [1, 2, 60]);
assert.deepEqual(viewer.changedSpots(size, width, height, 3).map(({ x, y }) => [x, y]), [[3001, 12]]);
assert.deepEqual(viewer.changedSpots(size, width, height, 60), []);
const small = viewer.shade(size, right, width, { left: 0, top: 0, right: width, bottom: height }, .1, 3, 10);
const coloured = [...Array(small.columns * small.rows).keys()].filter((i) => small.pixels[i * 4] - small.pixels[i * 4 + 2] > 60);
assert.deepEqual([small.columns, small.rows, coloured], [400, 3, [400 + 300]]);
"""
        trial = subprocess.run([shutil.which("node"), "-e", program, str(PACKAGE / "assets/compare.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(trial.returncode, 0, trial.stderr)

    @unittest.skipUnless(BROWSER and shutil.which("node"), "set REVIEW_TEST_BROWSER to a Chromium-family executable and provide node")
    def test_live_and_offline_pages_in_a_browser(self):
        before, after, render = scene()
        self.cli("init", "--manifest", self.manifest(question([("Before", encoded(before)), ("After", encoded(after)), ("Render", encoded(render))])))
        self.cli("prepare")
        self.cli("ready", "shader", "--evidence", "Synthetic fixture")
        offline = self.base / "offline.html"
        self.cli("html", "--output", str(offline))
        rows = [bytes((90, 90, 90)) * 3840] * 2160
        changed = bytearray(rows[0])
        changed[3 * 2001] = 130
        large = self.base / "large"
        large.mkdir()
        item = question([("Before", png(rows)), ("After", png([*rows[:1001], bytes(changed), *rows[1002:]]))])
        big = [*self.args("--state", str(large / "state"))]
        for command in (["init", "--manifest", self.manifest(item)], ["prepare"], ["ready", "shader", "--evidence", "Synthetic fixture"],
                        ["html", "--output", str(large / "page.html")]):
            subprocess.run([*big, *command], check=True, capture_output=True, timeout=60, env=self.env)
        host = subprocess.Popen(self.args("serve"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.env)
        try:
            live = json.loads(host.stdout.readline())["url"]
            job = self.base / "job.json"
            job.write_text(json.dumps({"live": live, "offline": offline.as_uri(), "large": (large / "page.html").as_uri(), "refresh": True, "phone": True,
                                       "screenshot": os.environ.get("REVIEW_TEST_SCREENSHOT"),
                                       "expected": {**expected(before, after), "block": [list(before[95][149]), list(after[95][149])]}}))
            trial = subprocess.run([shutil.which("node"), str(PACKAGE / "tests/compare_browser.js"), BROWSER, str(job)], capture_output=True, text=True, timeout=110)
            self.assertEqual(trial.returncode, 0, trial.stdout + trial.stderr)
        finally:
            self.cli("stop")
            host.communicate(timeout=10)


if __name__ == "__main__":
    unittest.main()
