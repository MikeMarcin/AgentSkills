# Export from a canonical SVG

Set `SKILL` to the absolute icon-design package folder. Put a trusted
`icon-design.json` beside the artwork. Omit unused keys. Every path is
relative to that file and stays below its directory.

```json
{
  "source": "Signal.svg",
  "icns": "mac/Signal.icns",
  "ico": {"windows/Signal.ico": [16, 24, 32, 48, 64, 128, 256]},
  "png": {"runtime/Signal.png": 512, "web/touch.png": 180}
}
```

```sh
uv run --script "$SKILL/scripts/icons.py" icon-design.json
uv run --script "$SKILL/scripts/icons.py" icon-design.json --check
```

The script pins the resvg renderer in its inline dependencies. Alternatively
use Python 3.11+ with the declared dependency installed. Render each size
from the vector. The supported subset uses inline attributes, internal
references and outlined text. Review trusted inputs before running. Check
mode writes no product files and returns 1 for missing or stale outputs.
For an audit, work on a disposable copy. Compare changed files visually
whenever a renderer or source changes.

## macOS

For an existing ICNS workflow, the exporter writes the 128, 256 and 512 point
entries at both scales. This lets macOS derive small icons from larger
artwork. On macOS 27 some dark rounded tiles with explicit 16 and 32 point
entries got a pale system backing. Test the actual target. Keep custom small
entries when required by the product and verified in the native view. Retain
existing asset catalogs or Icon Composer layers when those own the icon.

Inspect the bundle's Info.plist and copied resource. Run on a Mac with Swift,
using a fresh output folder. Pass a bundle for the final check or an ICNS to
test the file through a temporary application without launching anything.

```sh
swift "$SKILL/scripts/check-macos.swift" build/Signal.app "$work/renders" --dark-tile
iconutil -c iconset mac/Signal.icns -o "$work/Signal.iconset"
```

Look at the 16 and 32 point renders at 1× and 2×, then compare the larger
sizes. A 16 point Retina render and a 32 point 1× render can differ at the
same pixel count. The optional dark-tile check flags three or more light
neutral edges on a render. Inspect the exported images to confirm the
cause. Omit the flag for pale, multicolored or irregular shapes. Verify
caching with a fresh bundle path before changing any installed app.

## Windows and Linux

Match the project's ICO size list. Verify the frame directory, payloads and
resource compiler input, then inspect Explorer and the taskbar where
available. Check Qt window resources separately. For Linux, preserve the
desktop ID, scalable SVG and any fixed-size hicolor PNGs. Test the installed
desktop entry and distinguish it from the window icon.

## Web and mobile

Use the SVG for scalable web artwork and render the favicon ICO and requested
PNG sizes. Match the manifest, HTML links and touch icon. For mobile or
maskable surfaces, derive the full-bleed background and foreground layers
from the master geometry. Respect the consumer's safe area, opacity and
platform tooling. A pre-rounded desktop tile can be double-masked. Inspect
the launcher masks, appearance variants and shipped asset catalog before
claiming platform support. The helper exports image files only.
