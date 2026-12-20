# Prepare and rebuild an edit

## Check the input before opening it

Use the consumer’s trusted receipt key, independent of the supplied packet.
The [profile](profile.md) and package-local validators work without a catalog
or acquisition installation.

```python
from refine_animation import profile
from refine_animation.receipt import reopen, local_read

session = profile(root)
raw = reopen(session, receipt, expected_digest, resolve, local_read)
```

Supply a consumer resolver `resolve(session, take, use)` for current grants
on this take and its dependencies. Check provider terms, performer and
recording-owner releases, attribution, withdrawal and processing locations.
Return the unique scoped grant for each use, or no grant if unresolved.
A supplied equivalent must bind the query, results, selection, checkout and
retrieval time to the trusted digest. The selection contains the profile
fingerprint and the query and results digests. A custom staged reader receives
the session and key and returns bytes. Never substitute a viewing copy.
Keep footage private. For an authorized new reference include feet, floor,
scale and recovery. A single view can guide timing. For reconstruction verify
synchronization and calibration. Require separate consent and transfer rights
before any hosted job.

## Private edit sheet

| Record | Fill before the next bake |
|---|---|
| Intent | Brief and control digests, track, half-open range, timebase, named landmarks, required audience and tolerances |
| Map | Reviewed ID, revision and digest, source and target hierarchy and rest signatures, role pairs, parent space, offsets, axes, scale, twist, mirrored or missing roles |
| Timing | Load, push, contact, overshoot and settle frames, phase anchors, time warp, release and easing. Preserve measured root travel separately |
| Solve | Tool and plug-in builds, basis, origin, units, rotation order, interpolation, scale rule, lock space and intervals, constraints and solver settings |
| Artist layer | Control names, authored curves, delayed secondary motion, deliberate deviations and versioned parents |
| Export | Import, solve, editable file and delivery hashes, exact rebuild steps, evaluated keys and residuals, dependency revisions and failures |

Align rest poses before transferring motion. Convert basis once and apply
rest-relative offsets in the map’s space. Pin the contact point to its surface
for the support interval, then release it. Check reach and deformation after
adjusting pelvis, chest, arm and counterbalance. A rest change invalidates the
map. For an incompatible gait use hand-authored beats on the target’s support
polygon. Preserve the artist layer as an input to future bakes.

## Small offline reference

For the supported world-space JSON rigs use the package’s
[reference solver](../scripts/refine_animation/edit.py). It reads a complete
track of up to 100,000 uniformly spaced samples starting at zero. The source supplies
`rig`, `track`, `timebase`, `count` and `curves`. Each control uses ascending
`[sample, x, y, z]` keys in metres, Y up and Z forward. The hinge rig solves
the arm and knees in constant-X planes. The tripod accepts keyed telescoping
segments. Use the consumer’s editor for other geometries or subranges.

```python
from refine_animation.edit import build, evaluate

edit = build(session, receipt, expected_digest, resolve, target, plan, reviewed_digest)
poses = evaluate(target, edit["editable"], len(edit["export"]))
assert poses == edit["export"]
```

Use [the two example plans](../tests/rigs.py) for the exact input shapes.
Supply a separately reviewed plan digest. Preserve the returned imported
poses, mapped or blocked curves, editable controls, recipe and evaluated
export separately from the source. Reopen the controls in a fresh workspace.
Check named contacts on reconstructed poses and compare normalized values
when editor file headers vary.
