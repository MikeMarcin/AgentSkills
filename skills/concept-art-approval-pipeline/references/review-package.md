# Art Review Package

Resolve `concept_art_skill_root` to the absolute directory containing the loaded
`SKILL.md`; run its bundled scripts by that path from the consumer working
directory. Build this canonical package to establish exact candidate identities
for every attended or offline art review.

## Input Manifest

Create a JSON input manifest referencing the review media:

```json
{
  "schema_name": "sample_studio.art_review_batch_input",
  "schema_version": 1,
  "project_id": "example-project",
  "title": "Environment kit concept-source review",
  "review_gate": "concept_source",
  "candidates": [
    {
      "candidate_id": "art-candidate:/example-project/environment/sample-door/v003",
      "asset_key": "sample-door",
      "display_name": "Sample door v003",
      "description": "Example object with a clear silhouette.",
      "scene_role": "Contextual asset for a sample environment.",
      "acceptance_criteria": [
        "Matches the approved visual style",
        "Reads in isolation and at gameplay distance"
      ],
      "known_concerns": ["Check proportions against nearby assets"],
      "isolation_media": [{"label": "Front alpha", "path": "refs/sample-door/front.png"}],
      "context_media": [{"label": "Environment mockup", "path": "refs/sample-door/context.png"}],
      "identity_files": []
    }
  ]
}
```

Allowed `review_gate` values:
- `concept_source`: approve an exact concept direction for art-bible integration and source prep.
- `generated_model`: put the GLB in `identity_files` and previews in `isolation_media`.
- `texture_repair`: put the repaired GLB and texture in `identity_files`; show de-lit comparisons.
- `game_export`: include the exact game-resolution export file in `identity_files`.
- `runtime_visual`: review an exact runtime visual candidate (separate from gameplay acceptance).

Every candidate needs at least one `isolation_media` and one `context_media`
item (PNG, JPEG, WebP, GIF, MP4 or WebM). `identity_files` binds exact artifact
bytes (GLB, texture atlas, sidecar record) into `candidate_digest` alongside
metadata and media SHA-256 digests.

## Build the Package

```sh
python3 "$concept_art_skill_root/scripts/build_art_review.py" \
  build \
  --input /path/to/art-review-input.json \
  --out /path/to/art-review-package
```

Next, present via [attended handoff](attended-review.md) by default, or
[offline review](offline-review.md) when requested or when `attended-review`
is unavailable.
