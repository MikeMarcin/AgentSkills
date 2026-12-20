# Matched comparison

| Record | Fill for both control and revision |
|---|---|
| Context | Project, intended audience, proof tier, editor or runtime build, camera, surface, marker, prop, clip and presentation digests |
| Contact | Phase, sample and seconds, support-relative or world point, confidence, expected position, measured residual and accepted tolerance |
| Motion | Plant drift, pad height, first contact time and distance, follow-through, recovery, root speed, deformation and export error |
| Evidence | Control, candidate and recipe identities, synchronized side and audience views at 1× and ¼× from the same samples, report hashes and a reproducible fault |
| Decision | Reviewer reference, time, revision, context digest, tier, answers and unanswered prompts |

Show both at normal viewing size. Ask which has clearer anticipation, weight
transfer and silhouette, where support breaks, and whether recovery leaves
time for the next move. Allow control, candidate, no improvement and revision.
Save partial feedback separately. Preserve pending status on missing proof,
abstention or an incomplete decision. A changed artifact, camera, audience,
recipe or tier requires new evidence. An editor preference cannot satisfy a
runtime requirement.

## Bind media and feedback

Use `refine_animation.review.comparison(request_id, context, files)`. Include
project, audience, tier and presentation in the context, with the viewing
settings above. Pass a mapping of logical names to bytes for `candidate`,
`control`, `recipe` and the evidence. Verify the claimed tier and completeness
of the proof with the consumer before issuing a question.

Preserve the pending record. Bind the reviewer’s answer to its `digest`.
Call `decide(pending, context, files, required_tier, verdict_ref, resolve)`
with current bytes. Only the trusted review adapter may resolve the opaque
reference to a verified answer containing `fingerprint`, `complete` and
`decision`. The fingerprint covers the entire pending record. Retain partial
answers privately. Rebuild changed evidence and ask again for that scope.
