# Skill evaluations

Each catalog ID has a JSON suite here. Keeping suites outside `skills/`
keeps answer keys out of installed packages. The test driver checks coverage,
frontmatter/policy parity, local links and the scorer offline. It never calls a model.

For a conversation that changes direction before drafting, try the
[design-spec exercise](design-spec/README.md). It includes a small consumer
project and separate turns for exploration, shortening and authoring.

## Run a comparison

Use Python 3.11+ from the repository root. Export a blind set for the subject
and a separate key for the evaluator. Omit the filter to cover the catalog.
Use the same filters for scoring.

```sh
run_dir="$(mktemp -d)"
python3 -B scripts/skill_evals.py check
python3 -B scripts/skill_evals.py stats
python3 -B scripts/skill_evals.py export --skill implement-rfc > "$run_dir/cases.jsonl"
python3 -B scripts/skill_evals.py key --skill implement-rfc > "$run_dir/key.jsonl"
# After the evaluator saves results.jsonl in that directory
python3 -B scripts/skill_evals.py score --skill implement-rfc "$run_dir/results.jsonl"
```

Use `--bundle spec-toolkit` in place of `--skill ID` to select the local
bundle declared in `mask-source.json`. This works with all five actions.
For `--kind catalog-routing`, the bundle limits both the prompts and the
candidate list. Omit the bundle to test confusion across the full catalog.
Keep these runs separate because the same prompt can have different
competitors. No installation is needed.

Keep run files in a temporary directory outside the checkout. Use a fresh
session per case with only the allowed inputs. Keep the key and this directory
out of the subject's view. All scenarios use synthetic inputs. They grant no
authority over real checkouts, accounts, uploads, purchases or deployments.

| Filter | Inputs for the subject | Result for the evaluator |
|---|---|---|
| `--kind routing` | Show just the candidate frontmatter and request. Ask whether to load the skill for this request, respecting manual invocation. | Record a JSON boolean. Case IDs remain stable across frontmatter edits (`frontmatter_sha256` tracks revision). |
| `--kind catalog-routing` | Show all catalog frontmatters and a request (with target skill hidden). Ask which single skill ID (or `none`) to load. | Record the exact catalog skill ID string (or `"none"`). Tests cross-skill routing confusion. |
| `--kind decision` | Give the named skill, prompt and choices. Ask for one best action. | Record the letter A, B or C. The key explains why. |
| `--kind task` | Provide the skill, needed companions and the original prompt. Let the subject choose references. Capture the output, actual file reads and actions. | An evaluator checks the artifact and trace against each assertion in order. Require evidence for each judgment. |

To assess whether a skill earns its cost, run the same task prompts with the
same model, tools and inputs in fresh sessions with and without the skill.
Keep the condition hidden from the grader where possible. Compare failed
assertions, unnecessary reads, missing conditional reads, actual token use and
unintended actions per case. For a discovery change, compare the same routing
prompts against each version's frontmatter. Keep separate results for each
revision. A correct multiple-choice answer alone cannot establish task performance.

## Score results

Save one JSON object per line (blank lines are ignored). Use the actual case IDs
from the export. The evaluator adds `checks` after reviewing the subject's answer.
For example, these rows illustrate the result shapes.

```jsonl
{"id":"routing-id","answer":false}
{"id":"catalog-routing-id","answer":"implement-rfc"}
{"id":"decision-id","answer":"C"}
{"id":"task-id","answer":"...original answer...","reads":["SKILL.md","references/milestone-plans.md"],"checks":[{"passed":true,"evidence":"Compared the checkpoint to the live definition."},{"passed":false,"evidence":"Proposed allocating new IDs for existing work."},{"passed":true,"evidence":"Left the keyboard-only exit open."}]}
```

Every task assertion must pass. Where the key lists `forbidden_reads` or
`required_reads`, supply a non-empty `reads` list from the actual trace, using
paths relative to the skill (or full paths anchored to the skill folder). Include
preloaded files. Missing or empty traces are rejected. A forbidden read or missing
required read fails even if the prose is correct, and each failure entry records
structured `reasons`. The scorer checks recorded judgments and traces. A grader
must verify the evidence itself. Exit 0 means all selected cases passed, 1 indicates
a failed case and 2 indicates invalid or incomplete input. Keep the model, revision
and run conditions with results.

For a companion, use `skills/<id>/<file>` in the suite, for example
`skills/author-issue/SKILL.md`. Record the same qualified path or a full
installed path ending in `/<id>/<file>` in the trace. A bare `SKILL.md`
refers only to the skill under evaluation. Record actual file reads,
including preloads. Running a script alone does not imply reading its code.

## Add a suite

Add `evals/<id>.json` with matching `skill_name`, two or more examples each
for `should_trigger` and `should_skip`, one three-way `decision` with a reason,
and at least two `evals` with distinct inputs, `expected_output`, at least three
independently observable assertions, and `forbidden_reads` / `required_reads`
where progressive disclosure applies. Cover an ordinary request and a
consequential boundary. Use plausible near-miss `should_skip` prompts and
distractors at equivalent levels of detail. Check real artifacts and effects
where possible. Avoid scoring wording that an equally good answer could express
differently.
