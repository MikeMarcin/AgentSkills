# Design record

## Scope and provenance

AgentSkills portable proposal v1, 20 December 2026. Michael asked for acquisition like the audio workflow and generic animation improvement as a separate pack. The [source map](SOURCE_MAP.md) records historical evidence. Only the [proposed RFC](rfcs/RFC-DRAFT-0001-portable-motion.md) defines acceptance.

## Decisions

| Decision and requirement | Status and actual answer | Rationale and effect |
|---|---|---|
| [Portable ownership](rfcs/RFC-DRAFT-0001-portable-motion.md#two-skills-with-one-boundary) | Requested split. Two independently callable packages are proposed. | Acquisition can be used alone. Refinement can start from a valid existing receipt. Consumer deployment is separate. |
| [Versioned records](contract/INTERFACE.md) | Proposed v1.0 | File and adapter routes share checks without a mandatory service. The consumer verifies current authorization and owns its private data. |
| [Rights and editing](design/WORKSHEETS.md) | Proposed. No acquisition or footage confirmed. | Explicit evidence per operation avoids leaking a source through a review proxy, hosted job or version history. |
| [Synthetic proof](design/SYNTHETIC-COURSE.md) | Proposed | Two disposable contexts expose path leakage and rig assumptions. Passing the exercise proves no commercial permission or runtime outcome. |

## Open frontier and explicit deferrals

The draft has no unresolved material fork for the bounded synthetic course. The current repository must be checked for a preexisting owner or package collision before editing. Reconcile any overlapping work instead of overwriting it. Real consumer audiences, source rights, transport, release paths, artistic decisions and engine tolerances are explicitly outside this pack. Defer any cross-consumer index, hosted acquisition, learned retrieval and automatic rollout.

## Checks and confirmation

- **Structure.** [Draft-check receipt](DRAFT-CHECKS.json) records the archived offline validator, exact generated view, schemas, coverage and negative controls. Command form is `python3 -B <implement-rfc>/examples/milestone-plans/validate.py milestone-plan.json`. The offline validator does not certify live references or semantic adequacy.
- **Design readiness.** Both outcomes are decomposed under the proposed contract. The second requires the first. Product proofs are out of scope.
- **Confirmation.** The user requested the split and portable functionality. No user confirmation of this revision, acceptance thresholds, reviewed motion or external release is recorded.
- **Execution eligibility.** Unevaluated. No ID reservation, baseline capture, deployment, live validation, source edit or synthetic execution occurred.

## Continuation

Use the [entrypoint](IMPLEMENTATION_PROMPT.md) only with a new implementation mandate. Start with package discovery and the scoped local listing. Preserve each consumer’s independence and keep the version and schema digest together.
