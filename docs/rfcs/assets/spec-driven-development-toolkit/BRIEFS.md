# Two ways to begin

These are synthetic examples of the proposed workflow. The example numbers are local to the exercise. They do not set toolkit defaults or describe a run performed during authoring.

## A discovery brief

**Goal** — Make a fresh checkout's quick start reliable. Inspect the installation guide and examples for 45 minutes. Permit documentation corrections only. Stop after checking the three listed examples or at the time limit.

| Observation | Disposition | Evidence to retain |
|---|---|---|
| A sample names a removed flag | Correct within the brief | A link to the supported option and a clean invocation |
| An unavailable download is already tracked | Link to the existing issue | Reproduction and matching symptom |
| The installer silently chooses a different target | File one independent card and stop short of changing the installer | Fixture, observed target and the desired observable check |
| A rearranged paragraph did not help | Keep in the working note if useful | No separate issue |

**Example card body.** A clean install with two configured targets must show the selected target before writing. Limit the change to the selection prompt. Verify with the two-target fixture and a single-target control. Link the quick-start observation and ask for a product decision if noninteractive behavior would change.

## A focused brief

**Workload** — Synthetic parser on the same 10,000-record corpus, pinned baseline and candidate identities, one machine, release configuration, fixed input ordering. Compare the median CPU time per batch after warm-up over five paired before/after trials. Baseline is 40 ms. Target is at most 32 ms. Require identical output and peak working memory at most 64 MiB. If repeated controls drift more than 5%, discard the comparison and investigate within budget.

**Stop** — First qualified candidate, three candidate evaluations or 90 minutes, whichever comes first. Count an inconclusive attempt against this example's budget. Further work needs an explicit extension.

| Attempt | Result | Disposition |
|---|---|---|
| Skip validation | 26 ms, one malformed record accepted | Reject. Output differs despite a lower time |
| Cache parsed fields | 30 ms, 81 MiB | Reject. Preserve the memory tradeoff |
| Stream the input | 34 ms, 53 MiB, equal output | Keep a measured improvement below the target. Stop at the third attempt and leave landing undecided |

If the control drifted by 7% on the third trial, that comparison would be inconclusive. Do not report its speedup as measured. The raw samples and hashes belong with an actual experiment.

## A reusable negative record

| Field | Synthetic value |
|---|---|
| Stable record and topic | `record:sample/cache-01` · parser field cache |
| Provenance | Fixture revision `parser-r1` plus patch `cache-a`. Test identities only |
| Hypothesis and conditions | Reuse repeated fields on the stated corpus under the 64 MiB limit |
| Finding | 30 ms at 81 MiB. The cache missed the memory guardrail |
| Applicability | This corpus, cache layout and memory limit only |
| Retest when | The cache becomes bounded, the corpus distribution changes, or a new brief explicitly changes the limit |
| Lifecycle | Synthetic measurement example, rejected for this brief, no review receipt, no commit, no landing |

For a real record, replace fixture labels with actual source and evidence identities. A historical report lacking a patch can remain searchable with the missing field disclosed. Never reconstruct an implementation commit from a timing result.
