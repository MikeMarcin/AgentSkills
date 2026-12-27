# /// script
# requires-python = ">=3.11"
# dependencies = ["resvg-py==0.6.0"]
# ///
"""Render a trusted local vector icon and package the outputs in its recipe."""

import argparse
import json
import math
import re
import struct
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import resvg_py


def read_svg(path):
    source = path.read_text(encoding="utf-8")
    if "<!DOCTYPE" in source or "<?xml-stylesheet" in source:
        raise ValueError("Use a standalone SVG without an external document type or stylesheet")
    root = ET.fromstring(source)
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        raise ValueError("Expected an SVG document")
    box = [float(v) for v in root.get("viewBox", "").replace(",", " ").split()]
    if len(box) != 4 or not all(map(math.isfinite, box)) or box[2] != box[3] or box[2] <= 0:
        raise ValueError("Use a positive square SVG viewBox")
    for node in root.iter():
        tag = node.tag.split("}")[-1]
        if tag in {"image", "feImage", "script", "foreignObject", "text", "style"}:
            raise ValueError(f"Replace <{tag}> with self-contained vector geometry and attributes")
        for key, value in node.attrib.items():
            key = key.split("}")[-1].lower()
            if key.startswith("on") or (key == "href" and not value.strip().startswith("#")):
                raise ValueError(f"Only internal SVG references are supported ({key})")
            for ref in re.findall(r"url\((.*?)\)", value, re.I | re.S):
                if not ref.strip(" \t\n'\"").startswith("#"):
                    raise ValueError("Only internal paint references are supported")
    return source


def ico(sizes, render):
    """Windows PNG frames. A zero width or height in the directory represents 256."""
    if not isinstance(sizes, list) or not sizes or any(type(s) != int or not 1 <= s <= 256 for s in sizes):
        raise ValueError("ICO sizes must be integers from 1 to 256")
    if len(set(sizes)) != len(sizes):
        raise ValueError("Duplicate ICO size")
    directory = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    payload = bytearray()
    for size in sizes:
        frame = render(size)
        offset = 6 + 16 * len(sizes) + len(payload)
        directory.extend(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(frame), offset))
        payload.extend(frame)
    return bytes(directory + payload)


def icns(render):
    # Native 128, 256 and 512 point slots, each at 1x and 2x.
    # macOS scales these for small views. Check this choice on the target OS.
    slots = [(b"ic07", 128), (b"ic13", 256), (b"ic08", 256),
             (b"ic14", 512), (b"ic09", 512), (b"ic10", 1024)]
    body = bytearray()
    for tag, size in slots:
        frame = render(size)
        body.extend(struct.pack(">4sI", tag, len(frame) + 8))
        body.extend(frame)
    return struct.pack(">4sI", b"icns", len(body) + 8) + body


def build(recipe):
    config = json.loads(recipe.read_text(encoding="utf-8"))
    base = recipe.resolve().parent
    if not isinstance(config, dict) or set(config) - {"source", "png", "ico", "icns"}:
        raise ValueError("Expected an object with source and png, ico or icns outputs")

    for key in ("png", "ico"):
        if not isinstance(config.get(key, {}), dict):
            raise ValueError(f"{key} must map output paths to pixel sizes")

    def local(value, suffix):
        if not isinstance(value, str) or Path(value).is_absolute() or Path(value).suffix.lower() != suffix:
            raise ValueError(f"Expected a relative {suffix} path")
        path = base / value
        if ".." in path.parts or path.is_symlink() or not path.resolve().is_relative_to(base):
            raise ValueError(f"Keep files inside the recipe directory: {value}")
        return path

    svg = read_svg(local(config.get("source"), ".svg"))
    frames = {}

    def render(size):
        if type(size) != int or not 1 <= size <= 4096:
            raise ValueError("Pixel size must be an integer from 1 to 4096")
        if size not in frames:
            data = resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size, skip_system_fonts=True)
            if struct.unpack_from(">II", data, 16) != (size, size):
                raise ValueError("Check the SVG viewport aspect ratio")
            frames[size] = data
        return frames[size]

    outputs = {}
    for name, size in config.get("png", {}).items():
        outputs[local(name, ".png")] = render(size)
    for name, sizes in config.get("ico", {}).items():
        outputs[local(name, ".ico")] = ico(sizes, render)
    if "icns" in config:
        outputs[local(config["icns"], ".icns")] = icns(render)
    if not outputs:
        raise ValueError("Specify at least one output")
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe", type=Path)
    parser.add_argument("--check", action="store_true", help="report missing or stale assets without writing")
    args = parser.parse_args()
    try:
        outputs = build(args.recipe)
        changed = [p for p, data in outputs.items() if not p.exists() or p.read_bytes() != data]
        for path in changed:
            if args.check:
                print(f"Missing or stale: {path}", file=sys.stderr)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(outputs[path])
                print(f"Wrote {path}")
        if args.check and changed:
            return 1
        print(f"Verified {len(outputs)} output(s) from {args.recipe}")
        return 0
    except (ValueError, OSError, ET.ParseError, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
