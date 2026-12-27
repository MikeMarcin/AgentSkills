"""Exercise the command from a consumer directory, including paths with spaces."""

import io
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "icons.py"
SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
<rect x="10" y="10" width="80" height="80" rx="18" fill="#080820"/>
<circle cx="50" cy="50" r="20" fill="#00ccee"/></svg>"""


class IconTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / "Example App"
        self.base.mkdir()
        self.source = self.base / "Example.svg"
        self.source.write_text(SVG)
        self.recipe = self.base / "icon-design.json"
        self.config = {"source": "Example.svg", "icns": "app.icns",
                       "ico": {"win/app.ico": [16, 48, 256]}, "png": {"app.png": 512}}

    def command(self, *args, status=0):
        self.recipe.write_text(json.dumps(self.config))
        result = subprocess.run([sys.executable, "-B", SCRIPT, self.recipe, *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def check_frame(self, data, size):
        with Image.open(io.BytesIO(data)) as frame:
            self.assertEqual(frame.format, "PNG")
            self.assertEqual(frame.size, (size, size))
            self.assertEqual(frame.getpixel((0, 0))[3], 0)
            self.assertEqual(frame.getpixel((size // 2, size // 2)), (0, 204, 238, 255))

    def test_desktop_exports(self):
        self.command()
        self.command("--check")
        self.check_frame((self.base / "app.png").read_bytes(), 512)
        data = (self.base / "app.icns").read_bytes()
        self.assertEqual(struct.unpack_from(">4sI", data), (b"icns", len(data)))
        offset = 8
        expected = {b"ic07": 128, b"ic13": 256, b"ic08": 256,
                    b"ic14": 512, b"ic09": 512, b"ic10": 1024}
        while offset < len(data):
            tag, length = struct.unpack_from(">4sI", data, offset)
            self.assertGreater(length, 8)
            self.check_frame(data[offset + 8:offset + length], expected.pop(tag))
            offset += length
        self.assertEqual(offset, len(data))
        self.assertFalse(expected)

        data = (self.base / "win/app.ico").read_bytes()
        self.assertEqual(struct.unpack_from("<HHH", data), (0, 1, 3))
        for i, size in enumerate([16, 48, 256]):
            w, h, _, _, planes, bits, length, start = struct.unpack_from("<BBBBHHII", data, 6 + i * 16)
            self.assertEqual((w or 256, h or 256, planes, bits), (size, size, 1, 32))
            self.check_frame(data[start:start + length], size)

    def test_read_only_check(self):
        self.command("--check", status=1)
        self.assertFalse((self.base / "win").exists())
        self.command()
        old = (self.base / "app.icns").read_bytes()
        self.source.write_text(SVG.replace("#00ccee", "#aa0077"))
        self.assertIn("app.icns", self.command("--check", status=1).stderr)
        self.assertEqual(old, (self.base / "app.icns").read_bytes())
        self.command()
        self.assertNotEqual(old, (self.base / "app.icns").read_bytes())

    def test_vector_only(self):
        for change in ['<image href="data:image/png;base64,AAAA"/>', '<use href="outside.svg#art"/>',
                       '<text>Missing font</text>', '<rect fill="url(file.svg#blue)"/>']:
            with self.subTest(change=change):
                self.source.write_text(SVG.replace("</svg>", change + "</svg>"))
                self.command(status=2)
        self.source.write_text(SVG.replace("100 100", "100 90"))
        self.command(status=2)
        self.assertFalse((self.base / "app.png").exists())

    def test_invalid_recipe_writes_nothing(self):
        for key, value in [("ico", {"win.ico": [16, 512]}), ("png", {"a.png": 0}),
                           ("icns", "../other.icns"), ("icns", "Example.svg")]:
            with self.subTest(value=value):
                original = self.config[key]
                self.config[key] = value
                self.command(status=2)
                self.config[key] = original
        self.assertFalse((self.base / "app.png").exists())
        self.assertFalse((self.root / "other.icns").exists())
        self.assertEqual(self.source.read_text(), SVG)


if __name__ == "__main__":
    unittest.main()
