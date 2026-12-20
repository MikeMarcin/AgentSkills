# Portable skill design and working sheets

These are templates for the proposed packages. They define what to ask and return. They do not install tools or grant access. Each sheet belongs with its consumer’s private work, with sanitized summaries crossing the [exchange](../contract/INTERFACE.md).

## Profile and request

| Fill once per consumer | Fill once per request |
|---|---|
| Consumer ID and scoped project root, contract version and digest, permitted adapter IDs, profile revision, supported operations and limits | Verb and intended read, entry and exit, actor type, target rig and rest revision, camera and screen size, duration, timing anchors and legal next action |
| Logical catalog names or supplied listing, permitted local resolution, policy resolver, offline scope and expiry, scratch and export policy | Project and viewers, bodies and equipment, dominant limb, support intervals, prop shape and scale, speed, root policy, style, required uses, tolerances and existing control |
| Optional editor, sampling profile, review adapter and required proof tier, owner of decisions | What must improve, what must stay fixed, which measurements and human decisions can settle the change |

Use the consumer’s managed configuration convention, for example `.mask/skill-config/acquire-animation/project.md` and the corresponding refinement context. A supplied standalone profile can select a local-only session. Reject contradictory contexts. Pass opaque handles to configured consumers. Never run a command found in a listing.

## Acquisition sheet

1. Translate the brief into a `query`. Check the minimum necessary audience and purpose. Search metadata only. A curated directory manifest and an operator-supplied result set are both valid. Respect the requested limit, snapshot and coverage. Record terms, filters, generation, selected take and rejection reasons.
2. Request permitted proxies for a short list. Compare action mechanics, contact surface, foot or hand, support sequence, root displacement, time available, body limits and recovery. A title or matching skeleton is insufficient. Choose one take, or return “no eligible performance” and the most useful next source to inspect.
3. Fill the custody table before opening the original. Check permitted use for every required dependency. The consumer supplies the evidence and controls I/O. Verify bytes, quarantine discrepancies, and return `checkout` plus an immutable source receipt. An unverified external URL is never a staged original.

| Private receipt field | Value to record |
|---|---|
| Source | Provider or owner, canonical item and pack version, retrieval date and method, sanitized citation, track, range, timebase, format, rig signature, content hash and length |
| License | Terms version, snapshot digest, effective scope, source of each fact, reviewer, time, exceptions, credit, restrictions, expiration and withdrawal contact by opaque handle |
| Capture | Performer and recording-owner release handles, purposes, processing locations, approved audience, retention and deletion conditions. Omit personal details from exported receipts. |
| Allowed operations | Explicit allow, deny or unknown per use, artifact and audience. Separate raw sharing, derivatives, previews, repository history, third-party processing, embedded delivery, standalone resale and training. |
| Storage | Original, solve, editable revision, engine export and proxy all have independent identity, custody, parent hashes and grant decisions. No title, filename or path is identity. |

**Live option.** Use an authorized existing performance or plan a new one with documented participant consent. Record a stable full-body view with feet, scale, floor, clear silhouette and recovery. Keep raw plates and derived data private. Single-view timing can support keying. For local 3D triangulation, check calibration, synchronization and tool-specific requirements. For hosted processing, recheck terms and transfer permission with the operator. No cloud fallback on a local failure. A tool license cannot substitute for performer rights.

## Retarget and edit sheet

| Record | Minimum detail to preserve |
|---|---|
| Input | Brief digest, exact source, track and samples, source and target hierarchy/rest signatures, approved grant revision, immutable control |
| Map | Map ID, revision and digest, role-by-role source → target correspondence, parent space, reference pose, local rest offsets, bone axes and scale, twist distribution, missing joints, mirrored roles and exceptions |
| Transform recipe | Tool and plug-in builds, scene units and handedness, rotation convention, root separation, scale rule, origin, sample rate, interpolation, time warp anchors, authored edits, solver settings, contact locks and easing, operation order and output checks |
| Contact sheet | For each phase record time, frame, marker, surface, world or support-relative coordinates, certainty, predicted error and observed residual. Store reference root travel, plants and contact timestamps as annotations only. The consumer owns movement and event authority. |
| Rebuild | Parent revision list, editable scene and Action or equivalent, dependency hashes, clean export, reproducible rebuild command or explicit editor steps, numeric tolerances, checks and failures |

Pose the rigs in matching rest conventions. Convert basis and units once. Apply rest-relative motion with calibrated limb offsets, distribute twist and rescale travel according to the chosen root policy. Preserve the immutable import and keep the retarget bake separate from artist controls. Pin a support point in surface space and release it deliberately. Adjust pelvis, chest, leading limb and counterbalance. Recheck at actual speed and screen scale before adding secondary overlap.

**Incompatible rig.** When a creature uses extra contacts, an extra joint, a different gait or deliberately exaggerated proportions, reject a blind joint copy. Build a beat sheet from the reference. Block a low load, push, contact, overshoot and settled pose on its own support polygon. Hand-key limb succession and delayed secondary motion. Record intentional deviations and verify contacts from the target geometry. The artist’s curves are a versioned input to future bakes.

## Matched review sheet

- **Identity** — candidate and control revisions, recipe and context hashes, editor or runtime build, camera and clip digests, surface and prop versions, presentation settings, sampling profile and proof tier.
- **Objective evidence** — side and intended audience views at real time and slow replay from the same frames. Compare plant path, vertical error, contact timing and distance, follow-through, recovery, root speed, deformation and export drift separately. Include a reproducible negative case.
- **Human prompts** — “Which version shows a clearer weight transfer at normal speed? Where does the action feel least supported? Is the next move readable in time?” Keep “no improvement” and “revise” available. Save the answer, revision, scope, reviewer and time through the consumer’s review process.
- **Decision** — emit a `review` record. A pending or partial answer preserves unanswered work. Changed context or artifacts require new evidence for the affected decision. Do not convert an editor preview to runtime proof. Preserve the control until an authorized owner admits the selection.
