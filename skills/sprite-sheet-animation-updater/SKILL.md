---
name: sprite-sheet-animation-updater
description: Create, revise or validate fixed-cell sprite animations while preserving character identity, registration and loop continuity.
---

# Sprite sheets

Read the consumer's `.mask/skill-config/sprite-sheet-animation-updater/project.md`
and asset metadata when available. Otherwise inspect the runtime and approved
strips. Record cell and sheet size, row order, frame counts, padding, resource
names, loop behavior and placement rules.

## Make and inspect a strip

Use the cleanest approved frame as the model. Work one horizontal row at a
time with `imagegen` for bitmap work (if unavailable, use the project's
approved bitmap tool or manual frames). Specify exact frame count and
transparency.
Keep the neutral body fixed for fidgets. Measure the body separately from
props, effects and shadows. Avoid prop colors that fool the detector.

Check nonempty frames, transparent gutters, bounds, body scale, horizontal
registration and foot baseline. Allow travel only where intentional. Play
loops through the last-to-first transition and one-shots through their exit.
Inspect expressions and movement on actual light and dark backgrounds,
including faint glows and pale props.

## Validate and integrate

Prefer the project's validator when it owns the strip list and thresholds.
Run the installed `scripts/validate_sprite_sheet.py` by absolute path from
the consumer with `--sheet FILE --cell-width W --cell-height H --columns C
--rows R --animations name:frames,... --json`. Use `--preview PATH` for a
review image outside runtime assets.

The built-in detector recognizes only the sample blue body and its defaults
assume a ~160x160 cell (`--body-width-range 69:78`, `--body-height-range 78:90`,
`--body-center-range 79:84`, `--max-center-drift 4`). Override those ranges for
compatible blue sprites at other cell sizes (such as 64x64); for non-blue
characters pass `--no-body-check` **and run a consumer-owned body check**. A
layout pass alone cannot verify identity.

Update resources, bundling, metadata and regressions together. Preserve
Reduce Motion, idle selection and transition rules. Keep first-run clips
out of idle rotation. Run image checks, focused tests and the resource build.
Retire assets only after all references end.
