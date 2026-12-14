---
name: trellis-image-to-3d
description: Prepare reference views for TRELLIS, generate GLBs with hosted TRELLIS v1 or TRELLIS.2, run provider work orders or audit GLB materials and Roblox mesh budgets offline.
---

# TRELLIS image to 3D

Pass the flags below to the installed `scripts/trellis_client.py` using Python 3.
Resolve file arguments to absolute paths. Choose the operation first.

## Local tasks

- **Prepare** — Isolate one object per view. For sheets, scenes or damaged
  masks follow [input preparation](references/input-preparation.md).
  Inspect the resulting alpha before upload.
- **Audit** — Run `--audit-glb MODEL.glb --audit-out REPORT.json`.
  Add `--pbr-required` to require base-color and packed metallic/roughness
  textures on every material. For a game-resolution derivative, follow
  [Roblox export](references/roblox-export.md). Neither task needs a provider.

## Hosted generation

Use the registered Gradio adapters. This sends the selected images to a
Hugging Face Space. Respect upload scope and compute constraints. Use MCP
only if requested. For endpoint details or failures see
[provider reference](references/trellis-space.md).

1. Choose `trellis1` for a single view, consistent multiple views or explicitly
   requested Gaussian extraction. Choose `trellis2` for single-image PBR.
   Never silently drop views, switch providers or relax PBR requirements.
2. Run `--provider NAME --probe --capabilities-out CAPS.json` before generation.
   Use `--free-only` throughout a free-only request. Install missing client
   dependencies in an isolated environment. Check authentication with
   `--check-token`. If needed and authorized, the owner can enter their token
   privately via `--setup-token`. Keep it out of chat, logs and Git.
3. Use `--provider NAME --image INPUT.png --output-dir NEW_DIR --seed 0`.
   For v1 multiple views replace `--image` with repeated `--multi-image FILE`.
   For required PBR add `--pbr-required` and inspect the downloaded GLB audit.
   Provider claims alone cannot establish channel presence.
4. Inspect `model.glb`, previews and `trellis-run.json`. Report absolute paths,
   provider, capability digest, seed and settings. For color drift on good
   geometry, compare against freshly de-lit approved references. Preserve UVs
   and the original model. Save repairs as siblings with their own evidence.

## Durable attempts

For an `example_workflow.provider_work_order`, use `--work-order FILE`,
`--output-dir NEW_DIR`, `--capabilities-out CAPS.json` and
`--attempt-receipt RECEIPT.json`. Preserve input digests, API schema and
redacted receipts, including failures. Respect `waiting_for_quota` and
`waiting_for_provider`. Resume when eligible with the same request and a
new attempt ID and receipt path. Never escalate free work to paid compute.
