# Optional specification toolkit

`agentskills/spec-toolkit` is a strict superset of `agentskills/rfc`.
Both include `author-rfc`, `grill-rfc`, `grill-me` and `implement-rfc`.
The toolkit adds `author-issue`, `implement-issue`, `design-spec`,
`author-spec`, `implement-spec`, `attended-review`, `agent-docs`, `improve`,
`cpp-contracts` and `formal-verification`.
Grilling remains optional. Installing the bundle starts no
service and leaves the existing tracker and project settings in place.
For a smaller installation, select individual packages. The drafting commands
work alone. `implement-issue` and `implement-spec` also need `implement-rfc`,
which carries the scripts they use.

## Explore before drafting

Use `design-spec` to work through an idea in chat. It works alone, even
without a registry. A capability lookup alone belongs to `agent-docs`.
Use `grill-me` for an explicit interview or `grill-rfc` to challenge an RFC.
Ask for `author-spec` at any point to take the conversation into a proposed
diff. Direct drafting also works. For one checkable task
use `author-issue`. None of these choices accepts or starts the work.

## Find a spec

Use `agent-docs` to list current contracts, search for a behavior or open an
exact path at a selected revision. Carry the path and revision into
`author-spec` for a proposed change or `implement-spec` for approved work.
A linked RFC or issue can explain the history. A standalone spec also works.

## Which implementation command to use

Use `implement-issue` for one named live issue, `implement-spec` for an
accepted standing spec change and `implement-rfc` for RFC work. Each has its own
steps and stopping point, and none needs a parent. Keep `implement-rfc`
installed for its scripts and references. `implement-spec` with an issue ID
still works. Keep the project's configuration under
`.mask/skill-config/implement-rfc/`.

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

Both bundles use the same nine `sdd-` roles. Before upgrading from `rfc-`
roles, [finish active assignments and review the role changes](role-adoption.md).
Keep project addenda and historical records. After setup, start a fresh host
session and verify the selected roles. A pinned installation keeps its own names.

## Switch from the RFC bundle

From the intended project, check `mask capabilities --json`, `mask list --json`
and `mask status --json`. Refresh the approved catalog with
`mask tap fetch agentskills --json`. Confirm that
`mask bundle show agentskills/spec-toolkit --json` lists the skills above.

Run each preview separately. Check the skills, versions, setup effects and
project paths. For an authorized change, repeat that command with
`--approve-plan HASH` in place of `--dry-run`, using its own `data.plan_hash`.
Resolve collisions and conflicting pins before continuing.

If the project uses an older RFC bundle, first review and apply
`mask bundle upgrade agentskills/rfc --dry-run --json` as above. Address
any retired packages and their project integrations before switching.

1. Preview `mask bundle install agentskills/spec-toolkit --dry-run --json`.
   Skip this step if the project already uses an earlier toolkit.
2. Preview `mask bundle upgrade agentskills/spec-toolkit --dry-run --json`.
   Installation preserves existing locked versions. Upgrade brings in the
   current bundle membership and eligible workflow updates. Check that the
   selected RFC workflows support the specification entry points.
3. If the project has an RFC bundle selection, preview
   `mask bundle uninstall agentskills/rfc --dry-run --json`. Expect no skill
   removals. If any appear, keep both selections and inspect the actual
   toolkit membership. Remove only the old bundle selection. Uninstalling
   the individual `implement-rfc` skill would break `implement-issue` and
   `implement-spec`, which use its scripts.
4. Check `mask status --check --json` and review the declaration and lockfile
   diff. Keep existing project rules, plans, claims and pending reviews.

To switch back, restore the RFC bundle selection first, then preview removal
of the toolkit. Check that separately selected tools remain installed.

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
--policy POLICY` from implement-rfc. Use the active skill directory, such as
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
