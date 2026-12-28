---
name: improve
description: Explore ways to improve an area within a budget, run measured optimization trials, or find prior wins and failed attempts by workload.
---

# Improve

Choose the path that fits the goal. Use `SKILL_DIR` for this installed skill
and keep working notes and studies in the selected workspace.

## Explore an area

For a broad goal such as “improve the quick-start guide in 30 minutes”,
use the [discovery note](discovery.md). Agree on the scope, permitted changes
and stop condition. Keep small trials in notes and link known duplicates.
Only propose a new issue for a distinct outcome with an owner boundary,
expected benefit and check. If requested, use `author-issue` with the
observation as origin. If unavailable, keep the finding in the note.
Filing needs separate authority. Stop at the first agreed limit.

## Test an optimization

For a measurable target such as “reduce parser CPU time to 32 ms”, follow
[focused experiments](references/experiments.md). Set the baseline, workload,
comparison, guardrails and budget before trial one. Preserve failed and
inconclusive results as well as wins. Stop on the first qualified target
or exhausted budget.

Keep the baseline unchanged and runnable beside each candidate. A qualified
trial is not yet a promotion. Make a candidate the new baseline only after every
required check has passed on that exact version. A check that did not run has
not passed, so leave the baseline in place and tell the owner what is missing.

## Retrieve evidence

`python3 "$SKILL_DIR/scripts/results.py" DIRECTORY find "workload terms"` reads plain
`trial-*.json` records from individual studies. Each `improvement.result.v1`
contains the original brief, inputs, source identity, decision, effect,
dispersion, applicability, retest trigger and lifecycle fields. To record
a verified later event use `attach MEASUREMENT_SHA landing REFERENCE` in
place of `find QUERY`. The other fact kinds are `commit` and `review`.
Facts are write-once alongside the exact result. Inspect the cited evidence.
For old records map known conditions and samples explicitly, leave missing
fields null and label superseding evidence and incompatibilities. A result
alone cannot establish current guidance. Cite a reviewed current source too.
