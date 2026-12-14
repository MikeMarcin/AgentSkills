# Modeled Character Assets

Read for humanoid characters or fitted equipment modeled for a game. Resolve
project numbers, files, naming and acceptance limits from the consumer.

## Consumer contract and sculpting

- Inspect the consumer importer, runtime renderer, asset manifests, rig and
  source ownership before planning: record file/accessor limits, decoded
  texture and instance costs, animation clip names/durations, fitting bounds
  and player-camera scale.
- High-poly-first sculpting need not obey runtime mesh budgets; preserve the
  editable high-quality source separately from the game-resolution derivative
  (retopology, UVs, normal/material bake, LODs, portable export).
- Use region-by-region reference crops as a focus map, not an instruction to
  split the mesh or alter an established rig/art style. Treat generated
  concepts as perspective illustrations, not calibrated orthographics — verify
  against whole-body silhouette, joins and game-scale views, preserving
  accepted regions unless directed or a join defect requires reopening.
- Correct equipment interfaces within a recorded bound rather than distorting
  anatomy or hiding contact with camera angles; state what changed.

## Pose, baking and export traps

- Check bind pose **and** animation poses (including intermediate frames)
  before freezing fitted geometry. Sample triangle interiors (not only
  vertices) in both authoring precision and posed Float32/export output;
  distinguish soft overlap from hard intrusion, and record preexisting
  animation defects separately from new asset defects.
- Simplify derivatives by measured visible/functional error (bind-pose
  similarity alone misses posed sleeve/equipment divergence). Bake normals and
  materials with real UV gutters in the runtime tangent basis.
- Audit serialized accessor counts, texture decode cost, instance
  multiplication and file bytes alongside triangle count. Avoid needless
  exact-float normal splits. Qualify rigid bone children or mixed exports in
  the native importer — exporter-valid layouts can still crash a consumer.
- Set tolerances proportional to the real failure mode; do not churn topology
  over a microscopic shared-boundary UV sliver with no texel/mip conflict.

## Gates and recoverable handoff

- Qualify each gate independently: art quality, source geometry, portable
  export, native runtime render, gameplay binding and performance. Compare
  source vs exported renders under identical camera/light at both close and
  player-camera scale.
- Save checkpoint, hash, status and tool session IDs after meaningful work;
  inspect uncertain job outcomes before re-running (separate execution
  sandboxes may hide running processes). Keep large history archives separate
  from the editable consumer source, verify consumer-local transfer and state
  explicitly which gates passed vs remain pending.
