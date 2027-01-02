# Specification toolkit

The `agentskills/spec-toolkit` bundle holds these skills:

- `spec-toolkit-core`: the scripts and guides that the commands below share
- Specs, RFCs and issues: `design-spec`, `author-spec`, `author-rfc`, `author-issue`, `grill-rfc`,
  `grill-me`, `implement-spec`, `implement-rfc`, `implement-issue`
- Around the work: `agent-docs`, `attended-review`, `improve`, `cpp-contracts`, `formal-verification`

Installing it starts no service and leaves the existing tracker and project settings in place.
For a smaller installation, select individual skills and include `spec-toolkit-core` with any
`author-` or `implement-` command. Without it, a command names it, gives the install command and
changes nothing.

## Explore before drafting

Use `design-spec` to work through an idea in chat. It works alone, even
without a registry. A capability lookup alone belongs to `agent-docs`.
Use `grill-me` for an explicit interview or `grill-rfc` to challenge an RFC.
Ask for `author-spec` at any point to turn the conversation into a [spec package](packages.md). It comes
back with the spec text, its RFCs and their issues, and with the one command that builds them. Direct drafting also works.
For one checkable task use `author-issue`, and for a change without a new promise `author-rfc`.
None of these choices starts the work.

## Find a spec

Use `agent-docs` to list current contracts, search for a behavior or open an
exact path at a selected revision. Carry the path and revision into
`author-spec` for a proposed change or `implement-spec` for approved work.
A linked RFC or issue can explain the history. A standalone spec also works.

## Which implementation command to use

A spec is built by its RFCs and an RFC by its issues. Each command uses the one below it, so one is enough:

- `implement-spec` for a spec package, for an accepted spec that isn't true yet, or for several RFCs or issues at once. It hands each one
  to the command below, in order, until everything holds.
- `implement-rfc` for one RFC. It works through the RFC's issues and closes it.
- `implement-issue` for one live issue.

None needs a parent: a bug can be just an issue, and a one-time migration just an RFC. `implement-spec` with an
issue ID still works. All of them read the project's configuration from
`.mask/skill-config/implement-rfc/`, which keeps its name.

For a C++ promise, use `cpp-contracts` to check the affected translation
units and run a focused regression with enforcement. Supply GCC 16+ for
these checks. The comments leave the ordinary C++20 build unchanged.

## Consider a model or proof

Most changes need neither. When a property depends on schedules or input
combinations that examples miss, `formal-verification` helps compare a
direct test with a small model or proof and tie the result to real code.
It works alone and installs no solver. Design, drafting, implementation
and the checklist work without it. An inconclusive exploration blocks
nothing. A reproduced contract failure still counts, and evidence that an
adopted requirement asks for stays open until it exists.

## Upgrading native roles

The toolkit has nine `sdd-` roles, and `spec-toolkit-core` sets them up. Before upgrading from `rfc-`
roles, [finish active assignments and review the role changes](role-adoption.md).
Keep project addenda and historical records. After setup, start a fresh host
session and verify the selected roles. A pinned installation keeps its own names.

## Upgrade to the shared core skill

Before `spec-toolkit-core`, the scripts were in `implement-rfc`, and one was in `author-issue`.
`mask bundle upgrade agentskills/spec-toolkit` adds the new skill and moves the helper roles to
it. Approve its setup once. Settings, cards, plans, claims and saved runs stay as they are.

No script is left at an old path. In the same change, edit the project's own files that run one:

| Was in | Folder or file | Now in `spec-toolkit-core` |
|---|---|---|
| `implement-rfc` | `scripts/`, `schemas/`, `config/`, `examples/` | the same folder |
| `implement-rfc` | `references/`, except `import.md` | `references/` |
| `author-issue` | `scripts/draft.py` | `scripts/draft_issue.py` |

Look in the commands of `.mask/skill-config/implement-rfc/project.json`, in CI and in
the project's scripts. Edit that file before the upgrade, because a later edit needs the setup again.
Also look for code that picks `implement-rfc` out of `.mask.lock.json` by its name to get the scripts.
Settings paths such as `.mask/skill-config/implement-rfc/` don't change.
If worktree setup was approved for `implement-rfc`, approve it again for `spec-toolkit-core` with
`mask integration approve --linked-worktrees --reuse-setup spec-toolkit-core`.

## Switch from the retired RFC bundle

`agentskills/rfc` no longer exists. A project that still selects it keeps working on its locked
versions, but `mask upgrade` stops with `bundle.unknown` until the project switches.

Fetch the catalog with `mask tap fetch agentskills --json`. Then preview each command with
`--dry-run --json`, check its skills, versions, setup and paths, and apply it with
`--approve-plan HASH` from its own `data.plan_hash`. Resolve collisions and conflicting pins first.

1. `mask bundle uninstall agentskills/rfc`. Expect it to remove the skills of that bundle and their
   helper roles. Do this first: the older `implement-rfc` and the new core skill set up the same
   roles, and MASK refuses both together.
2. If `implement-rfc` was also selected by hand, run `mask upgrade agentskills/implement-rfc`.
3. `mask bundle install agentskills/spec-toolkit`. This brings them back with the rest of the
   toolkit, in one version. Approve its setup.
4. `mask status --check --json`. Review the declaration and lockfile diff, then follow
   [the steps for the core skill](#upgrade-to-the-shared-core-skill).

## Upgrade from the earlier improvement skill

The skill is now `improve`. When upgrading an earlier toolkit, expect
`agentskills/improve` to replace the bundle's `agentskills/improvement`.
If you installed the old skill separately, preview `mask install agentskills/improve
--dry-run --json` first. Update saved invocations and script paths, then preview
`mask uninstall agentskills/improvement --dry-run --json` for the old manual
selection. Review each plan as above. Respect any holds or local edits.

Keep the study directories, trial files and attached facts unchanged. The
`measurement` action still reads `improvement.result.v1`. Rewriting a trial
would break its link to the original evidence.

## Preview an adapter

Adapters are disabled unless named in a separate trusted private policy.
Reference only files authorized for this project and reader. Keep service
addresses, access settings and identities in the owning tools. Supply their
exported records locally. The preset never contacts an endpoint. Example

```json
{"schema":"spec-toolkit.v1","project":"demo","actions":{
  "guidance":{"versions":[1,1],"input":"/private/example/.agent-docs.json"},
  "review":{"versions":[1,1],"input":"/private/example/returned.json"}
}}
```

Run `python3 scripts/toolkit.py --repo-root ROOT --skills DISCOVERY_DIR
--policy POLICY` from this skill. Use the active skill directory, such as
the consumer's .agents/skills. Inventory reports each adapter separately.
Require `--action NAME` before using that connection. Exit 2 holds the
selected action if disabled, unavailable, incompatible or misrouted.
The two version numbers are the allowed inclusive reader majors. Current
readers accept only their exact v1 format. Use `--help` for the action names.

Compare the returned digest with the input immediately before using the
reported producer command. Check current project, origin, routing, exact
revision, permissions and applicability with that tool. The preview confirms
reader presence and format only. It never authorizes a write or establishes
a verdict, claim, delivery, landing or completion. Preserve native history
and pending records when disabling an action. Remove just that policy entry.
