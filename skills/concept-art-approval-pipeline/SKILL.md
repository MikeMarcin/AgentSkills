---
name: concept-art-approval-pipeline
description: Manage 3D and multi-gate game art (props, characters, GLBs) from concept references through model, texture, export and runtime visual gates with decisions bound to exact assets.
---

# Concept art approval

Start at the requested stage. Inspect existing decisions before generating
anything. A decision covers only the reviewed bytes and gate. Default to
explicit human decisions at visual gates. Honor delegated iteration within
its scope and stricter project requirements. Keep pending decisions pending.

Use the consumer's `.mask/skill-config/concept-art-approval-pipeline/project.md`
or [establish the profile](references/project-config.md). Resolve asset,
art-bible, evidence and manifest paths from the consumer, scripts from this
skill. Before planning modeled characters or fitted equipment, read
[character assets](references/character-assets.md). For Roblox preparation,
export or binding, read [Roblox Studio handoff](references/roblox.md).

## Review one candidate or a batch

1. Establish the asset key, catalog ID, dimensions, intended scene role,
   criteria and known concerns. Show isolation views and real scene context
   at useful scale. Inspect and fix obvious defects before presentation.
2. Follow [review package](references/review-package.md) to write the input
   manifest and build the canonical package with a stable ID per decision,
   putting exact models, textures or exports in `identity_files` as the gate
   requires.
3. For human review, resolve `attended-review` by name and follow the
   [attended art handoff](references/attended-review.md) (`init --legacy`,
   private `serve --tailscale` with optional pass-through hub, original media,
   prepared snapshot and validated handback). Verify publication and share the
   private URL; continue unrelated work while waiting and report missing setup.
   When `attended-review` is unavailable or offline review is requested, read
   [offline review](references/offline-review.md). Respect an explicit in-chat
   review request without manufacturing a package verdict.
4. Reconcile saved decisions against the batch, candidate digests and gate.
   Partial feedback can guide revisions. A package verdict requires every
   decision and all downstream claims false. Preserve rejected versions as
   inactive evidence. Give changed bytes a fresh review.

## Advance only the accepted stage

- **Concept** — Use `imagegen` for bitmap work (if unavailable, request or use
  the project's approved bitmap generator/manual inputs). Center one object per
  clean view, usually orthographic front, side and top plus optional
  three-quarter. Remove labels, ground planes and cast shadows. Check actual
  transparent PNG corners and bounds, including after key removal. Keep the
  approved sheet and board; update active references, art-bible inputs and
  provenance.
- **Generation** — Follow `trellis-image-to-3d` before preparing commands.
  Save approved alpha inputs, any keyed fallback, preparation record, commands
  and status in a versioned package. Never send contact sheets. Default to
  seed 0 and multiple approved views where supported; use single-view fallback
  only after review failure or provider refusal and within request scope. Check
  the GLB, preview, run record and digests before model review.
- **Texture repair** — For good geometry with color drift, compare matching
  materials across freshly de-lit approved references, original atlas and
  repair. Prefer deterministic UV-preserving correction; repaint only for
  semantic defects, checking islands, padding and seams. Keep the original.
  Save sibling GLB, texture, comparison board, run JSON and status, and require
  human approval of the exact repaired pair.
- **Export and runtime** — Keep editable sources separate from game-resolution
  derivatives. For animated assets (including Mixamo), record clips, rig and
  export settings; check scale, axes, skeleton and intermediate poses. Only
  promote approved files, update runtime manifests, LFS and requested scene
  bindings, and test rendering/play in the target with captures.

Parse changed manifests, verify paths, rerender affected pages and rebuild
changed books. Run project checks and `git diff --check`. Report the current
gate, integrated assets and remaining decisions.
