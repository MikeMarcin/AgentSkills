# Contributing to AgentSkills

Use the live RFC and local issue-board contracts. The implement-rfc skill automates this process, but human contributors can satisfy the same requirements without a particular agent. Read root/nested instructions, claim a bounded card, implement only owned paths, run focused acceptance checks, keep docs truthful, and commit explicit paths.

Do not treat a detailed RFC packet as completed work. Record actual baseline/integration commits and leave unavailable native-platform cards open. No mandatory broad test matrix or model/runtime subscription is implied. Tests use disposable local fixtures; live private source/auth changes require explicit scope.

Use existing Git authentication and avoid adding credentials to skills, config, output or logs. Public projects must keep their contributor contract readable without access to private skill content.

Original contributions use the repository's [MIT License](LICENSE). Preserve
third-party copyright and license notices and record adapted sources in
[skill provenance](docs/development/skill-provenance.md).

When changing shared skill content, edit the canonical AgentSkills source through ordinary Git, not a per-project copy. MASK deploys links and has no automatic commit/push or writeback synchronization. Bootstrap and retired-copy provenance remain in `docs/development/`; active deployment uses MASK.

## Shared specification tooling

What a spec, an RFC, an issue and a plan are each for, and what each command does, is in
[Specs, RFCs and issues](docs/specs/specs-rfcs-issues.md). Read it before you change one of these skills.

[`spec-toolkit-core`](spec-toolkit-core/README.md) is the shared library behind authoring and
implementation. It has no user command. The
[offline authoring validator](skills/implement-rfc/examples/milestone-plans/validate.py)
and [plan adoption](spec-toolkit-core/scripts/milestone_plan.py) already
use the same [plan contract](spec-toolkit-core/scripts/milestone_plan_contract.py).

Keep schemas, validation, project discovery, tracker operations, continuation
and evidence handling shared. Each entry point defines what the user asked
to draft or deliver, and never sends its reader to another command's `SKILL.md`.
An issue can stand alone, and an RFC can stand without a parent spec. The optional
`improve` skill owns its experiments and can hand a finding to `author-issue`.

Edit shared code and shared instructions only in `spec-toolkit-core/`. MASK installs each
skill alone and has no dependencies between skills, so `implement-rfc` carries a generated
copy of the code, and each command carries copies of the instructions it uses. Run
`python3 -B scripts/sync_toolkit_core.py --write` after an edit; without `--write` it checks
the copies and names any that differ. Before making the library a package of its own, verify that a standalone RFC
install can still run its scripts and that existing projects can resume with their original
settings, claims and plans.
Keep `.mask/skill-config/implement-rfc/` and the existing schema IDs stable.

## Skill evaluations

Add or revise the matching [evaluation suite](evals/README.md) when a skill's
trigger or behavior changes. Run `python3 -B scripts/skill_evals.py check`.
The offline test driver checks the catalog and scorer. Behavioral comparisons
use blind prompts and separate evidence-based grades.

## Local checks

Use Python 3.11 or newer and Git. The cpp-architecture-rules tests need Python 3.13 or newer; the test driver uses the running interpreter when it is new enough and otherwise a `python3.13` (or newer) on `PATH`, and fails when it finds none. Set up test dependencies in an isolated environment:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -B scripts/verify_documentation.py --root .
.venv/bin/python -B skills/implement-rfc/scripts/validate_portable_agents.py --source-only
.venv/bin/python -B scripts/run_tests.py
```

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.
The dependency file supplies jsonschema and Pillow for schema and image fixtures.
The test driver requires jsonschema so schema validation cannot disappear behind
dependency skips. Native platform tests still skip where the platform is unavailable.
These checks launch no models and use disposable fixture roots.

To include the actual public MASK command paths, clone ManageAgentSkills using
your existing repository access, then select that local checkout explicitly:

```sh
.venv/bin/python -B scripts/run_tests.py --mask-program /absolute/path/to/ManageAgentSkills
.venv/bin/python -B scripts/verify_mask_examples.py --mask-program /absolute/path/to/ManageAgentSkills
.venv/bin/python -B scripts/verify_rfc_bundle.py --mask-program /absolute/path/to/ManageAgentSkills
.venv/bin/python -B skills/implement-rfc/tests/verify_toolkit.py --mask-program /absolute/path/to/ManageAgentSkills
.venv/bin/python -B scripts/verify_selected_skill_imports.py --mask-program /absolute/path/to/ManageAgentSkills
```

The bundle/import checks bind a committed source revision, defaulting to HEAD;
commit the candidate first or pass `--source-revision COMMIT`. They use local bare
remotes and temporary consumers, leaving your real registry and personal links alone.
Pass `--rfc-revision OLDER_COMMIT` to `verify_toolkit.py` to rehearse migration
from a previous RFC installation and check the shared workflow upgrade.
Add `--upgrade-toolkit` to exercise both bundle upgrades, check that only
retired packages leave the selection and try the issue entry point with the
older shared workflow.

[CI](.github/workflows/checks.yml) always checks portable source, documentation and
offline tests on Linux/Python 3.11. While AgentSkills is private, companion checks
run locally because the job token cannot read another private repository. Public
runs require the public MASK checkout and integration checks; a failed checkout
fails the job. Native driver qualification and human decisions remain separate
from fixture and CI results; see the [preview scope](docs/development/public-preview.md).

## C++ contract checks

Edit the lexer in `skills/cpp-architecture-rules/scripts/cpp_architecture_rules/`.
Run `python3 -B scripts/sync_cpp_lexer.py --write` to refresh the standalone
copy in `cpp-contracts`, then run without `--write` to check parity.
Run `python3 -B -m unittest discover -s skills/cpp-contracts/tests -v`.
The native cases select `g++-16` on PATH or an explicit `CPP_CONTRACTS_CXX`
driver. A missing default driver skips those tests. A selected incompatible
driver fails. Use a native run to verify actual enforcement.

## Animation exchange

Keep the canonical schema, examples, profile and shared Python modules under
`skills/acquire-animation/`. Regenerate standalone refinement files with
`python3 -B scripts/sync_animation.py --write`. Run without `--write` to check
parity. A contract change requires an agreed version, updated digest and
conformance checks on both sides.

With the development dependencies above, run the offline exercise from the
repository root. Use a new output directory to retain the synthetic handoff.

```sh
python3 -B -m unittest discover -s skills/acquire-animation/tests -v
python3 -B -m unittest discover -s skills/refine-animation/tests -v
python3 -B scripts/animation_course.py --output artifacts/animation-course
```

Open each consumer’s `normal.png` and `quarter.png` in an animated PNG viewer.
Each pair shows the same sampled poses at both speeds. Compare `measurements.json`
with the deliberately isolated `slide.json` and `late.json` controls. The
exercise checks each pending bundle after deleting both source roots. Its
`conformance.json` records the source revision for clean tracked inputs,
package manifest digests, schema identity and per-rig results. Receipt times
vary. No simulated answer is a human decision. The disposable
`verify_selected_skill_imports.py` check also runs this course through MASK.
