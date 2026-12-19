# Run a focused experiment

The helper evaluates measurements you supply. Run the workload separately.
Choose a new study directory outside the installed skill. Run
`python3 "$SKILL_DIR/scripts/experiment.py" "$STUDY" start "$BRIEF"` with a JSON
brief like the following synthetic example. The statistic is median, the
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
`python3 "$SKILL_DIR/scripts/experiment.py" "$STUDY" trial "$TRIAL"` for each attempt.
Use the `brief_sha256` returned by `start` and total elapsed minutes.
Keep control and candidate sample counts equal to the baseline count.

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

The example yields `below target` with effect −6 ms. The candidate is
faster, but its median of 34 ms still exceeds 32 ms. Stop on `target` or
`budget`. If a reply is lost, inspect the saved trial and brief before
recording another attempt.
