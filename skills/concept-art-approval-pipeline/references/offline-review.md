# Offline Art Review Fallback

Use this fallback only when `attended-review` is unavailable or the user
requests an offline HTML review. First build the canonical package using
[review package](review-package.md).

## Review in Browser

Open `<art-review-package>/index.html` in a browser. The deterministic,
file-local page stores in-progress decisions in browser localStorage keyed by
batch ID, candidate ID and `candidate_digest`, so revised bytes never inherit
earlier verdicts.

The export button stays disabled until every candidate is resolved. Never treat
browser localStorage, screenshots, partial selections or chat phrases like
"approve the rest" as a verdict — ask the user to copy the complete JSON export
back to the agent.

## Validate the Export

Save the copied JSON to a temporary file and validate it against the manifest:

```sh
python3 "$concept_art_skill_root/scripts/build_art_review.py" \
  validate-verdict \
  --manifest /path/to/art-review-package/art-review-manifest.json \
  --verdict /path/to/exported-verdict.json
```

Validation checks exact batch and gate, complete partition of candidate
ID/digest pairs, candidate-bound notes, and schema
`sample_studio.art_isolation_review_verdict` v1 (`scope`:
`human_visual_isolation_only`) with all seven downstream claims left `false`:
art-bible integration, source-generation readiness, generated-asset approval,
texture-repair approval, runtime promotion, rights clearance and in-game
approval. Apply only accepted identities to the current gate's integration
steps; retain rejected identities as inactive evidence.
