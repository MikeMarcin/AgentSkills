# Project Configuration

Use when `.mask/skill-config/concept-art-approval-pipeline/project.md` is
absent. Infer missing paths from nearby manifests before inventing new ones.

## Minimal Profile

```yaml
project_key: example_project
art_bible:
  root: art_bible/projects/example_project
  pages_root: src/pages
  book_manifest: book.yaml
  generated_catalog: src/generated_images.yaml
  prompt_catalog: src/prompt_catalog.yaml
  source_refs_dir: src/assets/trellis_inputs/<kit_or_pack>
  approved_reviews_dir: src/assets/<kit_or_pack>/approved_reviews
runtime:
  root: code/example_game
  generated_trellis_root: assets/generated/trellis
  provenance_manifest: assets/manifests/generated_asset_provenance.json
  runtime_asset_root: assets/runtime
  texture_repair_tool: "<optional project command>"
asset:
  key: asset_key
  prompt_id: PROJECT_AB_000
  dimensions: unknown
  role: unknown
  runtime_family: runtime/environment
visual_constraints: [no readable text, no logos, clean alpha refs for TRELLIS]
validation:
  render_page: "<project command>"
  build_art_bible: "<project command>"
  project_checks: ["<project command>"]
```

## Asset State Vocabulary

Preserve these semantic states (even if project enum strings differ):
`draft` → `needs_revision` | `source_approved_needs_generation` →
`generated_needs_review` → `approved_for_promotion` → `promoted` | `rejected`
(retained as inactive evidence only).

## Review Board & Handoff Records

- **Review board** (one temporary image/PDF per attempt until approved): asset
  key/catalog ID, candidate views (front/side/top/optional 3/4),
  alpha/checkerboard proof, short description, scene context crop with callout,
  module repeat mockup (for kit pieces), acceptance question and gate/status.
- **Approved handoff records** (use a new version folder rather than
  overwriting prior attempts): source art, approved review evidence,
  alpha/keyed inputs, TRELLIS command doc, prepare/run JSON, kit/asset manifest
  row, provenance record, status note; plus sibling repaired GLB
  (e.g. `model_conceptmatch.glb`), de-lit comparison refs/board and repair run
  JSON when texture repair is used.
