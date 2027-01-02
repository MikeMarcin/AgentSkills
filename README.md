![AgentSkills — Shared instructions. Local context.](docs/assets/readme-header.svg)

**[Skill catalog](#available-skills) · [Use a skill](#use-the-skills-in-a-project) · [Workflow context](#configure-the-spec-rfc-and-issue-commands) · [Author a skill](#author-a-skill) · [Provenance](#provenance-and-current-deployment)**

A collection of canonical agent skills shared across projects and personal installations. Each skill lives under `skills/<id>/`; projects keep their own requirements and configuration while using directory links to the shared instructions.

The companion [ManageAgentSkills (MASK) repository](https://github.com/MikeMarcin/ManageAgentSkills) contains the CLI that validates packages, manages personal and project links and performs explicit source updates. This repository contains the skill payloads and their authoring workflow.

## Preview scope

This is a source preview of portable instructions and local helpers. The offline
checks and disposable MASK installation paths are intended for contributors;
host-specific loading and live model experiments have separate qualification
requirements. RFC-ASK-0012 native-driver acceptance and
RFC-ASK-0014's real-code experiment remain open. The
[preview record](docs/development/public-preview.md) names those limits, licensing
and security-reporting preparation.

## Available skills

Each skill has [evaluation cases](evals/README.md) for when to use it,
how to handle a consequential decision and what a successful result looks like.

| Skill | Use it for |
|---|---|
| [author-issue](skills/author-issue/SKILL.md) | Draft one checkable card and optionally file it with a stable identity. |
| [agent-docs](skills/agent-docs/SKILL.md) | Find capabilities to reuse or extend, browse standing specs, find task instructions and verify local references. |
| [improve](skills/improve/SKILL.md) | Explore a problem within a budget, test an optimization or find earlier experiments by workload. |
| [design-spec](skills/design-spec/SKILL.md) | Talk through a feature, compare options and change direction before drafting. |
| [author-spec](skills/author-spec/SKILL.md) | Turn a design into a spec that is ready to build: the text with its checks, the RFCs that deliver it and their issues. |
| [implement-issue](skills/implement-issue/SKILL.md) | Implement or resume one named live issue, then stop. |
| [implement-spec](skills/implement-spec/SKILL.md) | Build a whole spec to the end, or the RFCs and issues you name, with `implement-rfc` and `implement-issue` as its tools. |
| [author-rfc](skills/author-rfc/SKILL.md) | Draft an RFC with its issues, revise supplied designs and packs, or propose amendments. |
| [grill-rfc](skills/grill-rfc/SKILL.md) | Optionally challenge RFC designs while keeping decisions, acceptance and draft artifacts consistent. |
| [grill-me](skills/grill-me/SKILL.md) | Stress-test plans, decisions or ideas through explicit-answer interviews, including nonsoftware topics. |
| [implement-rfc](skills/implement-rfc/SKILL.md) | Work through one RFC's issues and close it, import RFC packs, resume milestones, check RFC board status or usage, prepare RFC human review and verify closeout. Requires consumer workflow context. |
| [spec-toolkit-core](skills/spec-toolkit-core/SKILL.md) | Scripts and guides that the spec, RFC and issue commands share. They load it. It has no task of its own. |
| [attended-review](skills/attended-review/SKILL.md) | Collect human acceptance verdicts and microphone sound examples for protected candidates through hosted, private Tailscale or offline review. |
| [playtest-feedback](skills/playtest-feedback/SKILL.md) | Record someone playing a game or using an app while they narrate, then turn it into timed notes, a two-minute readout and draft cards. Uses OBS and local transcription. |
| [wizard](skills/wizard/SKILL.md) | Guide required manual steps one at a time with durable progress on native Windows and macOS. |
| [manage-agent-skills](skills/manage-agent-skills/SKILL.md) | Inspect and manage project, personal or fleet skill installations, upgrades, pins, readiness and recovery through MASK's JSON CLI. |
| [coauthoring](skills/coauthoring/SKILL.md) | Develop a long-form argument with the author, preserve voice and check reader understanding. |
| [checklist](skills/checklist/SKILL.md) | Answer a project's own short list of questions before accepting a spec or merging a feature, or set that list up. The questions live in each project. |
| [code-simplifier](skills/code-simplifier/SKILL.md) | Review or simplify a recent diff on request while preserving behavior. |
| [ux-design](skills/ux-design/SKILL.md) | Design, build and critique UX and visual design for web, mobile, desktop and Qt apps, game UI in Roblox or custom engines, and editors and developer tools, loading only the platform guidance a surface needs. |
| [icon-design](skills/icon-design/SKILL.md) | Design editable SVG app icons, export platform assets and check small macOS renderings. |
| [technical-humanizer](skills/technical-humanizer/SKILL.md) | Line-edit or review existing technical prose for precision, evidence and stance. |
| [writing-for-agents](skills/writing-for-agents/SKILL.md) | Write and review skills, AGENTS.md files and other instructions agents consume. |
| [trellis-image-to-3d](skills/trellis-image-to-3d/SKILL.md) | Prepare views, run hosted TRELLIS generation or audit GLBs offline for material and mesh requirements. |
| [pr-tour](skills/pr-tour/SKILL.md) | Build, edit, rehearse or resume an author's guided GitHub pull-request tour through the `bpr tour` CLI, without publishing on the author's behalf. |
| [bpr-cycle](skills/bpr-cycle/SKILL.md) | Read a BetterPullReview Review Cycle round through `bpr cycle` consumer commands or an offline Markdown export, act on it in the active harness and report by item. |
| [concept-art-approval-pipeline](skills/concept-art-approval-pipeline/SKILL.md) | Produce 3D and multi-gate game art (props, characters, GLBs) and use the `attended-review` companion for human visual gates. |
| [sprite-sheet-animation-updater](skills/sprite-sheet-animation-updater/SKILL.md) | Preserve character identity and validate fixed-cell sprite animation layouts. |
| [clang-split-refactor](skills/clang-split-refactor/SKILL.md) | Split oversized C++ files into responsibility-named files with libclang, keeping behavior, includes and guards correct. |
| [cpp-architecture-rules](skills/cpp-architecture-rules/SKILL.md) | Check a C++/CMake project's architecture rules with a fail-closed Python engine over a declared rule table. Needs Python 3.13+. |
| [cpp-contracts](skills/cpp-contracts/SKILL.md) | Write C++26 contracts in C++20 comments and check selected sources and tests with GCC 16+. |
| [formal-verification](skills/formal-verification/SKILL.md) | Decide whether a model check or proof adds evidence for one property, bound its claim and tie the result to real code. No solver included. |
| [disk-hygiene](skills/disk-hygiene/SKILL.md) | Audit disk growth and worktrees, preview pruning or archiving, and apply only an explicitly approved plan. Manual invocation. |
| [secret-scan](skills/secret-scan/SKILL.md) | Scan a checkout, its history or a release folder for secrets with a pinned scanner, and add the scan to commits and releases. |
| [acquire-animation](skills/acquire-animation/SKILL.md) | Find and stage one permitted take from a scoped motion library. |
| [refine-animation](skills/refine-animation/SKILL.md) | Retarget or hand-key a cleared performance, or find and fix faults in motion that game code generates, and compare it to its control. |
| [acquire-audio](skills/acquire-audio/SKILL.md) | Fill a game or product cue list library-first with rights-qualified, frozen and auditioned recordings, optionally retained in Git LFS or bound as Roblox assets. Library locations and holdings stay in consumer context. |

`implement-rfc` was imported first with the supplied seed provenance preserved. `manage-agent-skills` was added after the CLI contracts were verified. Source membership and deployment scope are separate. MASK user commands explicitly select personal skills; project declarations continue to select project workflows.

## Use the skills in a project

Install MASK using its [setup guide](https://github.com/MikeMarcin/ManageAgentSkills#install-once). MASK fetches this library from Git; you only need a separate AgentSkills clone to contribute. MASK requires Python 3.11+, Git and native directory symlink support. If its launcher is unavailable, use a known supported interpreter with `/absolute/path/to/ManageAgentSkills/mask.py`.

Approve the tap and preview the requested installation. Replace the project path
with your own:

```sh
mask tap agentskills https://github.com/MikeMarcin/AgentSkills.git --json
mask tap fetch agentskills --json
mask search --json
mask install manage-agent-skills --project /absolute/path/to/project --dry-run --json
```

Review the proposed actions and use the returned `data.plan_hash`:

```sh
mask install manage-agent-skills --project /absolute/path/to/project --approve-plan RETURNED_HASH --json
mask status --project /absolute/path/to/project --check --json
# Remove this individually selected skill:
mask uninstall manage-agent-skills --project /absolute/path/to/project --dry-run --json
```

`install` and `uninstall` preserve unrelated selections. `register` prepares an
existing declaration in a fresh clone or worktree.

Commit `.mask.json`, `.mask.lock.json` and consumer context so other checkouts can restore the same selections and versions. Ignore generated entries under `.agents/skills/`, `.claude/skills/`, `.gemini/skills/`, `.agents/skills.json` and generated agent role files (`.agents/agents/sdd-*.md`, `.claude/agents/sdd-*.md`, `.codex/agents/sdd-*.toml`). Preserve unrelated real skills and unmanaged discovery manifests.

For hosted art approvals, install the flat `agentskills/art-review` bundle. It selects `concept-art-approval-pipeline` and its required `attended-review` companion together. Run `mask bundle install agentskills/art-review --project /absolute/path/to/project --dry-run --json`, inspect the two selections, then apply the same command with `--approve-plan RETURNED_HASH` in place of `--dry-run`.

### Specification toolkit

`agentskills/spec-toolkit` holds the commands for specs, RFCs and issues, their shared
`spec-toolkit-core` skill, `design-spec`, `grill-rfc`, `grill-me`,
`agent-docs`, `attended-review`, `improve`, `cpp-contracts` and
`formal-verification`. [Switching from the retired RFC bundle](skills/spec-toolkit-core/references/toolkit.md#switch-from-the-retired-rfc-bundle)
keeps both grilling skills available. Installing the
toolkit leaves tracker selection unchanged and starts no services.
Only the native C++ contract checks need GCC 16+. Supply the compiler separately.
`formal-verification` is advice for the rare property that examples miss. It
adds no solver, stage or required record, and the other workflows run without it.

For an early idea, try `$design-spec Could we let teachers share a reading
list? Maybe send everyone a copy.` Change direction in the same conversation,
for example, “Actually, corrections should reach everyone who saved it.”
Stop there, ask for a short note or say `author-spec`. That writes a
[package](skills/spec-toolkit-core/references/packages.md) with the spec text, the
RFCs that deliver it and their issues. Open alternatives and the test that would
distinguish them travel with it. It ends with one command, such as
`/implement-spec /path/to/the/package`, which accepts the package and builds all of it.
You can also start directly with `author-spec`.

`design-spec` works alone. The drafting handoff needs `author-spec` and `spec-toolkit-core`. For an existing toolkit, preview
`mask bundle upgrade agentskills/spec-toolkit --dry-run --json` after fetching
the new catalog. See the [toolkit guide](skills/spec-toolkit-core/references/toolkit.md).

A spec is built by its RFCs and an RFC by its issues. `implement-spec` takes the whole
spec, or any RFCs and issues you name, and hands them to `implement-rfc` and
`implement-issue`. You can also start those two yourself for one RFC or one issue. All three use the scripts and guides of the
`spec-toolkit-core` skill and the same consumer configuration.
[Specs, RFCs and issues](docs/specs/specs-rfcs-issues.md) says what each one is for.

To [find existing capabilities](skills/agent-docs/SKILL.md#find-an-existing-capability)
before choosing an implementation, try
`python3 .agents/skills/agent-docs/scripts/agent_docs.py --root . discover "double charge" idempotency`.
This searches project documentation for candidate owners even without a registry.
Registered current contracts can also surface here. To keep a long guide searchable
without including it in every applicable task, use the
[contract context option](skills/agent-docs/references/setup.md).

To [browse standing specifications](skills/agent-docs/SKILL.md#browse-standing-specs),
ask `agent-docs` to list current specs or find a behavior. You can also run
`python3 .agents/skills/agent-docs/scripts/agent_docs.py --root . specs`
in a project with the toolkit installed. Add `--search "retry"` to find
matches or `--show docs/retry.md` to open a registered contract.

## Personal selections and project context

Use `mask install ID --user --dry-run --json`, followed by the same command with
`--approve-plan HASH` instead of `--dry-run`, to select personal skills.
Inspect with `mask list --user --json` and `mask status --user --check --json`.

Personal and project selections are explicit; this repository supplies no default
consumer deployment. Keep consumer-specific paths and behavior in
`.mask/skill-config/<skill-id>/project.md`. Bundled scripts resolve relative to the
installed skill, while consumer paths resolve relative to the consumer.

## Configure the spec, RFC and issue commands

Install the `agentskills/spec-toolkit` bundle. It holds the commands for specs, RFCs and issues, the
`spec-toolkit-core` skill with the scripts and guides they share, and the optional tools around them.
See [which command does what](skills/spec-toolkit-core/references/toolkit.md). Each command can also be
installed by name, but all of them need `spec-toolkit-core` and say so when it is missing.

After approving the tap and configuring the consumer context below, fetch its catalog
and review this installation:

```sh
mask tap fetch agentskills --json
mask bundle show agentskills/spec-toolkit --json
mask bundle install agentskills/spec-toolkit --project /absolute/path/to/project --dry-run --json
mask bundle install agentskills/spec-toolkit --project /absolute/path/to/project --approve-plan RETURNED_HASH --json
mask status --project /absolute/path/to/project --check --json
# Remove this bundle contribution while retaining separately selected companions:
mask bundle uninstall agentskills/spec-toolkit --project /absolute/path/to/project --dry-run --json
```

The review includes the setup of the shared helper roles. Bundle install preserves
manual selections and exact locks. Bundle uninstall removes only its local contribution,
preserving separately selected, overlapping, held and locally edited members. Future
definition changes and newer unheld skill versions are reviewed together with
`mask bundle upgrade agentskills/spec-toolkit --dry-run`. Ordinary `mask upgrade`, including
`--all`, includes installed bundles too. Pins, exact selectors, manual/overlapping
membership and local edits are preserved; conflicting constraints need an explicit choice.
The `agentskills/rfc` bundle has retired. See
[switching from it](skills/spec-toolkit-core/references/toolkit.md#switch-from-the-retired-rfc-bundle).

New runs default to `direct`: the current session plans, codes, checks, integrates and
does the upkeep, and dispatches no agents. For work with several milestones, choose
`--strategy coordinator-implementer`: a low-effort coordinator and one fresh
provider-routed `sdd-implementer` per milestone or post-review engineering round. Explicit
strategy choices and preserved runs retain their selection; see
[strategy selection](skills/spec-toolkit-core/references/strategy-selection.md).

> [!IMPORTANT]
> These commands need the consumer’s own repository facts and rules. A deployed link alone does not configure them.

The workflow reads exactly two consumer-specific files:

```text
<project>/.mask/skill-config/implement-rfc/project.json
<project>/.mask/skill-config/implement-rfc/project.md
```

Use this repository's [project configuration](.mask/skill-config/implement-rfc/project.json) and [project rules](.mask/skill-config/implement-rfc/project.md) as structural examples. Adapt the complete repository identity, paths, issue lanes, verification commands and rules to the consumer. Do not copy another project's facts unchanged or embed them in the shared skill. The [inherited example](skills/spec-toolkit-core/examples/projects/sample-review/) is historical reference, not an active default.

After configuring the consumer, verify the settings and inspect the board through the linked skill:

```sh
python3 /absolute/path/to/project/.agents/skills/spec-toolkit-core/scripts/project_config.py --repo-root /absolute/path/to/project
python3 /absolute/path/to/project/.agents/skills/spec-toolkit-core/scripts/audit_board.py --repo-root /absolute/path/to/project
```

The resolver selects an explicit `--repo-root` first, then `IMPLEMENT_RFC_PROJECT_ROOT`, then the invocation working directory's Git worktree root. Missing or mismatched context refuses. It does not select a consumer from the resolved skill symlink. Cards use the canonical multi-RFC schema; see the [board command contract](skills/spec-toolkit-core/references/bookkeeping.md). Native role requirements depend on the selected strategy; the default `direct` needs none, and `coordinator-implementer` requires the `sdd-implementer` adapter, prepared by MASK's reviewed setup.

## Author a skill

Create `skills/<id>/SKILL.md` with matching frontmatter:

```markdown
---
name: example-skill
description: Describe the task this skill handles and when to use it.
---

# Example skill

Write the instructions an agent needs to perform the task.
```

Use a portable lowercase ID such as `example-skill`. MASK's package convention accepts single-line plain or quoted `name` and `description` scalars. Keep supporting files inside the package; linked, special and case-colliding entries are rejected. Validation is passive and does not execute skill code. [writing-for-agents](skills/writing-for-agents/SKILL.md) covers writing the description and instructions.

Edit canonical files here, leaving project-specific facts in consumer context.
`mask skill validate example-skill --json` validates the version in a fetched tap,
not uncommitted files in your working tree. After publishing a source revision,
run `mask tap fetch agentskills --json` before validating it. To inspect every
fetched package, use `mask skill validate --all --json`.

For changes to the shared workflow, run this check from the repository root:

```sh
python3 -B skills/spec-toolkit-core/scripts/validate_portable_agents.py --source-only
```

Check the management procedure's public CLI examples against the selected MASK checkout with:

```sh
python3 -B scripts/verify_mask_examples.py --mask-program /absolute/path/to/ManageAgentSkills
```

The example scenario uses disposable projects and local bare remotes. Run `python3 -B scripts/verify_documentation.py` for the issue/RFC structure gate, and choose focused helper tests for the behavior being changed. Follow [CONTRIBUTING.md](CONTRIBUTING.md), the [RFC tracker](docs/rfcs/README.md) and the [issue board](docs/issues/README.md).

## Updates and ownership

> [!NOTE]
> Development links observe local source edits. Normal installations use locked
> artifacts; `mask upgrade` selects newer versions and prepares them. Running hosts
> may need a restart to load changed skills.

Use `mask update` to refresh MASK and tap catalogs. Preview `mask upgrade --dry-run`
for the current checkout, then apply the reviewed plan with `--approve-plan HASH`.
Add `--user` for personal skills or `--all` for every registered checkout plus
personal skills. Version holds survive upgrade; required setup still reconciles.

Do not edit MASK's internal registry or delete a real skill directory to bypass a collision. `unregister PATH` removes only unchanged owned links and leaves the declaration and source intact. For interrupted operations, inspect `recover --inspect` before choosing a recovery action.

### Retiring the old launcher

Desktop clients such as T3 Code can manage remote sessions directly. The
`remote-station` package and its temporary `implement-rfc` forwarders have
retired. MASK fleet management and provisioning are independent.

1. Finish active work and confirm no station is writing to the checkout.
   Before removing the old skill, inspect any opt-in Codex hooks with
   `python3 .agents/skills/remote-station/scripts/station_hooks.py off --dry-run --json`.
   If it finds station hooks, review `.codex/hooks.json`. For authorized
   removal, repeat without `--dry-run` and reload the hooks. Preserve
   unrelated hooks.
2. Inspect `mask list --json` and the project declaration. After the
   updated catalog is available, run `mask tap fetch agentskills --json`.
   Preview `mask bundle upgrade agentskills/spec-toolkit --dry-run --json`. From the older
   `agentskills/rfc` bundle, [switch](skills/spec-toolkit-core/references/toolkit.md#switch-from-the-retired-rfc-bundle) instead.
   Check versions, holds, local edits and setup. Review and apply one
   authorized plan at a time, replacing `--dry-run` with
   `--approve-plan HASH` using the returned `data.plan_hash`.
3. Bundle upgrades preserve manual selections. If the old skill remains
   individually selected, preview
   `mask uninstall agentskills/remote-station --dry-run --json` and apply
   the reviewed plan as above. Use `--user` for personal selections.
4. Verify `mask status --check --json`, the declaration and lockfile. Retire
   project wrappers and unused `.mask/skill-config/remote-station/station.json`
   separately. Preserve session data and any local edits. MASK does not own
   `launch_remote_station` or `launch_remote_station.cmd` on PATH. Remove only
   verified, unchanged copies once no checkout uses them.

## Provenance and current deployment

Original contributions are licensed under the [MIT License](LICENSE), adopted
by the owner on 2026-10-14. Adapted third-party material retains its original
copyright and license notices; the root license does not replace those notices.

Skill payloads, source declarations and consumer workflow context are versioned.
Generated links, adapters and backups are ignored. Normal installations use locked
artifacts; development links are an explicit authoring choice.

See [skill provenance](docs/development/skill-provenance.md) for original imports
and third-party notices, and [public preview scope](docs/development/public-preview.md)
for supported checks and pending acceptance. Historical consumer migration records
remain in `docs/development/`; their deployment facts are not installation defaults.
Filesystem links and bounded script invocation do not establish that an
already-running agent has loaded a skill.
