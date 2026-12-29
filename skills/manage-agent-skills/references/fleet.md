# Operate an enrolled MASK fleet

Use the selected MASK program's `capabilities --json`. Check the exact
`fleet.*` commands and flags in `data.commands` before running them. Central
taps also require version 1 of `data.fleet.tap_management` and compatible
device capabilities. Report a missing capability before attempting the operation.

## Inspect or enroll

Use `mask fleet device list --json` and
`mask fleet capability --device NAME --json` to inspect the binding and signed
device capabilities. Use repeated `--device NAME` on tap and maintenance
commands when the user names a subset. Check the preview's actual targets.

Enrollment requires an existing SSH alias, independently verified host key,
the device's signed identity and an explicit local grant. When enrollment
or authority changes are authorized, follow MASK's `docs/guides/fleet-enrollment.md`
for the local `fleet device authorize --policy FILE` and controller
`fleet device enroll NAME --ssh-config-alias ALIAS --binding FILE` previews
and approvals. Keep Git and SSH credentials with their existing machine.
Tap delegation names exact repositories or trusted forge namespaces and
eligible scope aliases. Rollout, upgrade, project Git commits and program
updates have their own grants.

## Verify shared projects even when zero packages change

Check `data.fleet.project_inventory` in capabilities. If missing, report the
limitation and use authorized direct checks. First compare
`fleet device list --json` with the user's actual primary checkout inventory.
Account for extra grants, distinct personal choices and feature exceptions.
A grant list alone cannot tell you which primaries are missing.

1. Fetch the approved controller taps. Preview `fleet upgrade --all --dry-run --json`.
   Read `data.project_check.peer_differences`, each target's controls, bundle
   drift, deployment and blockers. Zero changes and `fleet.packages_current`
   say nothing about omitted selections or publication.
2. Use the MASK rollout guide's private v1 inventory. For each repository,
   supply the controller checkout, reviewed origin, full default-branch revision
   and expected device/scope pairs. Give exceptions explicit reasons. Run
   `fleet upgrade --all --inventory FILE --dry-run --json` before and after.
   This mode checks projects and can still propose personal upgrades.
3. Compare local and published selections, pins, bundles, locks, payloads and
   Git histories. Keep newer local work visible when upstream is stale. Resolve
   conflicting choices explicitly. On one reviewed base use the ordinary project
   upgrade preview for bundle membership and versions. Verify setup and status.
   With publication authority, commit only reviewed paths, publish once and
   confirm the live tip. Never publish unrelated commits.
4. Fast-forward safe primaries through normal Git. Protect local work, branches
   and holds. Review exact `register` on a fresh clone or `repair` on an existing
   checkout, approve its hash and run `status --check --json`. Verify the
   declaration and exact lock against the published revision. Avoid independent
   re-resolution on followers. Check ungranted primaries only through separately
   authorized access. Never expand grants to turn a missing row green.
5. Repeat both previews. Report publication, Git revisions, control matches,
   verified deployments, grant coverage, direct checks and exceptions separately.
   Require `data.project_check.converged` for a verified inventory. Without it,
   state what remains unverified, even after a successful apply. Continue safe
   projects independently and name offline or unknown results.

## Choose the operation

| Intent | Command after `mask` |
|---|---|
| List centrally owned taps | `fleet tap` |
| Add an approved catalog binding | `fleet tap NAME URL` |
| Remove an unused fleet-owned catalog binding | `fleet untap NAME` |
| Fetch a catalog on the controller | `tap fetch NAME` |
| Roll out one skill to authorized personal scopes | `fleet install SOURCE/ID` |
| Review skill upgrades across granted scopes | `fleet upgrade --all` |
| Review an exact MASK program update on enrolled devices | `fleet update` |

Fleet install requires a configured desired-state repository and a fetched
controller tap. Use `--project-alias ALIAS` for an explicitly requested project
rollout. Use the controller's configured import mode or the user's selected mode.
Delegated tap sources use the device's own Git access. Forwarding requires a
separate static source grant. Fleet upgrade can also propagate a reviewed
canonical Git commit of project controls to eligible checkouts.

For a mutation, run the exact command with `--dry-run --json`. Review its
targets, authority and effects, including the controller's own catalog entry
for tap changes. Additions to at least one device can approve the controller
tap. Subset removals retain it. Apply the same command and target flags with
`--approve-plan HASH --json`, where HASH is `data.plan_hash`. Catalog changes
leave fetch and deployment to their own tasks.

Inspect exit status, `error.code`, `data.complete`, and each device result.
Check `data.controller_result` for tap changes. Exit 9 means some effects
remain unverified. Report those devices and the verified effects separately.
Retry a lost tap or maintenance acknowledgement using the same command and
hash. Preview again for changed plans or devices offline during preview.
Use `fleet tap` for current catalog state and `fleet operation show ID` for
a rollout's recorded outcome. A receipt reports its observed operation.
