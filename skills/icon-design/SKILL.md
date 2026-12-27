---
name: icon-design
description: Design, redraw, audit or repair an app icon, launcher icon or favicon. Create editable SVG artwork, export ICNS, ICO and PNG assets, and check the packaged result at real display sizes.
---

# Icon design

Start with the product identity, the requested change and the platforms the
project actually ships. Inspect existing masters, generated files, build
bindings and tests. Keep an audit read-only. For a packaging fix, preserve
approved artwork. Toolbar controls and in-app navigation belong to UI design.

## Draw or refine

1. Pick a silhouette that explains this product next to its neighbors. For a
   family, compare the marks at the same size. Match optical weight, tile
   margins and light direction while keeping each silhouette recognizable
   without color. Use [the neon example](references/neon.md) only when it
   matches the brief.
2. Keep a single editable, self-contained SVG in the product repository.
   Use a square viewBox, paths, primitives, named gradients and local
   references. Separate the tile, mark and highlights. Outline necessary type.
   Keep strokes and negative spaces readable when the mark is 16 pixels wide.
   Inspect transparent edges on light, dark and selected backgrounds.
3. When only raster art exists, measure its bounds, landmarks, colors and
   transparent margin. Reconstruct the geometry, then compare with the
   approved image at large and small sizes. Disclose visual changes. Never
   wrap a bitmap in SVG or replace a reviewed master with a traced export.
4. Check the silhouette before adding effects. Keep a glow within the intended
   mask. If details close up, adjust spacing or simplify the geometry. Use
   an explicit optical variant only when the master fails at a required size.

## Export and verify

Read [platform packaging](references/packaging.md) for the recipe, commands
and native checks. Resolve scripts from this skill and paths from the
consumer's recipe. Generate only requested targets. Preserve project naming,
icon IDs, size sets and existing regeneration commands. Keep normal builds
independent of the authoring tools when they use committed assets.

Check the diff and regenerate with `--check`. Verify the bundle or installed
resource, including what the OS actually draws. Compare before and after at
the reported size, display scale and appearance. Report the master, outputs,
tool versions, observations and untested targets. Packaging checks alone
cannot establish native appearance. Leave signing, installation and release
to the project's authorized workflow.
