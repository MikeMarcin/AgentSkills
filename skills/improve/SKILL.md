---
name: improve
description: Explore ways to improve an area within a budget, run measured optimization trials, or find prior wins and failed attempts by workload.
---

# Improve

Choose the starting point that matches the goal.

- “Improve the quick-start guide in 30 minutes” starts with discovery.
- “Reduce parser CPU time to 32 ms” starts with a focused experiment.
- “What have we tried on this workload?” starts with the saved results.

## Discover improvements

For a broad goal, fill out the [discovery note](discovery.md) before exploring.
Work only inside the agreed area and change authority. Keep incidental trials
in notes. Link duplicates by known identity. Promote only an independent
outcome with a check, owner boundary and expected benefit. A local author-issue
draft can carry the observation as its origin. Filing needs its own authority.
Stop at the first agreed boundary, including an exhausted budget. Leave
larger changes for a separate decision.

## Focused optimization

Before trials agree on the target, source and comparison. Run
`python3 scripts/experiment.py NEW_STUDY start BRIEF.json` with a JSON
object like the following synthetic example. The statistic is median, the
reported spread is range, and effect is candidate minus baseline in the
declared units. Treat drift beyond the specified fraction as inconclusive.

```json
{"id":"parser-r1","workload":"parser","dataset":"10k","machine":"fixture",
 "build":"release","metric":"CPU","unit":"ms","revision":"base",
 "procedure":"warm up then five pairs","baseline":[40,40,40,40,40],
 "target":32,"direction":"lower","tolerance":0,"max_drift":0.05,
 "memory_mib":64,"max_minutes":90,"attempts":3}
```

Capture the actual baseline, build, dataset, hardware, samples and immutable
patch identity. Stop before changing conditions, when the first qualified
target is reached or when either budget is exhausted. Use a new linked brief
for revised goals. Single writer per study. Run
`python3 scripts/experiment.py STUDY trial TRIAL.json` for each attempt.
Replace the digest with the start result and report total elapsed minutes.

```json
{"brief_sha256":"replace","hypothesis":"Reduce CPU","change":"Stream records",
 "patch":"fixture-stream","conditions":["parser","10k","fixture","release"],
 "control":[40,40,40,40,40],"samples":[34,34,34,34,34],"equal_output":true,
 "memory_mib":53,"minutes":20,"applicability":"fixture only",
 "retest":"when the dataset changes"}
```

Inconclusive attempts consume budget. A faster wrong answer or an excessive
memory peak fails. Preserve the evidence, including rejected ideas and
uncommitted improvements. Leave historical unknowns explicit.

## Retrieve evidence

`python3 scripts/results.py DIRECTORY find "workload terms"` reads plain
`trial-*.json` records from individual studies. Each `improvement.result.v1`
contains the original brief, inputs, source identity, decision, effect,
dispersion, applicability, retest trigger and lifecycle fields. To record
a verified later event use `attach MEASUREMENT_SHA landing REFERENCE` in
place of `find QUERY`. The other fact kinds are `commit` and `review`.
Facts are write-once alongside the exact result. Inspect the cited evidence.
For old records map known conditions and samples explicitly, leave missing
fields null and label superseding evidence and incompatibilities. A result
alone cannot establish current guidance. Cite a reviewed current source too.
