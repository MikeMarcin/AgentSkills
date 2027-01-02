# Start, bound and hand over work

For a spec, an RFC or an issue. The command that sent you here says what to deliver and where to stop.
Its boundary holds wherever a file below describes a whole milestone or pack.

A spec is built by its RFCs and an RFC by its issues: `implement-spec` uses `implement-rfc`, and both use `implement-issue`. The user's
permission for the upper one covers what it hands down. A command never needs one above it.

## Start

`TOOLS` is the folder of this skill, `spec-toolkit-core`. If more than one installed copy fits, name the problem, keep the
installation as it is and stop before editing.

1. Run `TOOLS/scripts/project_config.py --repo-root ROOT --compact`, with `ROOT` as the absolute checkout. Read the
   `project.md` it reports and the repository instructions that apply. For personal storage or a remembered external
   tracker, read `TOOLS/references/personal-storage.md` first and pass the same storage arguments to every script.
2. Settle the way of working. An explicit `--strategy NAME` comes first, then the saved selection
   (`--preserved FILE`), then the default. Run `TOOLS/scripts/execution_strategy.py resolve --json` with what applies and keep the
   result with the work. Read the files in its `instruction_paths` and no other recipe.
   `implement-spec` decides who gets each RFC. The strategy says how one RFC or issue is then worked.
3. For a live issue or RFC, run `TOOLS/scripts/milestone_plan.py discover --repo-root ROOT --target ID --json`.
   - `absent` is normal. Use the target's own checks. Create no plan, spec, RFC, exemption or note about leaving them out.
   - For an adopted plan, follow `TOOLS/references/milestone-plans.md`. Its prerequisites and exits apply.
   - Damaged, stale, competing or incomplete: hold the affected writes, leave the plan as it is and report it.

If this project requires an issue and you can't file one, say so before you edit anything.

## One issue

1. Inspect the exact card: `TOOLS/scripts/issue_board.py --repo-root ROOT inspect ID --body --json`. On an external tracker
   keep its own key and use only what the selected adapter supports. What it can't show is unknown.
   Reconcile the owner, dependencies and any earlier claim, review or running command. If the issue is done or somebody else is
   working on it, report that and stop.
2. Read what the card links to. If it names specs, or work on a spec is part of it, follow [Working with a spec](specs.md).
3. In an adopted plan, bind just this issue: `milestone_plan.py inspect --repo-root ROOT --target ID --milestone MILESTONE
   --projection FILE --json`, where the file lists the issue's own selectors. Keep the binding with the work and compare it when you resume.
   It takes the place of the recipe's whole-milestone checkpoint.
4. Resume your own claim, or claim an eligible card through the tracker's guards (`issue_board.py --repo-root ROOT claim ID`).
   Then make the change within the issue's scope.
5. Run every check and review the issue requires on the finished version. Finish just this issue through the guards
   (`issue_board.py --repo-root ROOT finish ID --acceptance FILE --paths ...`, described in `TOOLS/references/bookkeeping.md`). In personal
   storage use its paired commit procedure. A partial result or a waiting review leaves the issue open.
6. This issue ends here, even inside a larger plan. Other issues, the stage's exit, the plan and the RFC stay as they are. Automatic repairs of
   links to the moved card are fine. Mention what you noticed outside the issue instead of fixing it. If the user asked for just this
   issue, stop. If `implement-rfc` or `implement-spec` has you working through several, go back to it for the next one.

## Hand over

Give every assignment, handover and checkpoint:

- the target and its live ID, the authorized change, its checks and the point to stop at
- the plan binding, the original spec link and the version the work started from, where they exist
- the exact candidate, what was proven, what is still open, and commands or writers still running

- comparisons that are still open, with the test that decides them, and the existing code to use or extend

A helper gets the same boundary and the command for its item, such as `implement-rfc` for an RFC. Pass paths and IDs instead of retelling what they say. Keep this where the project keeps its
handovers, in a place a new session in another checkout can find. Without one, use the card or the saved selection's folder and say where.
In an adopted plan a note on the card changes the card's fingerprint. Take the binding again after you add it, and say that the note is the only change.
Continue to the stopping point, a real blocker or a requested stop. A link gives no permission to do more.
