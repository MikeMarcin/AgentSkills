---
name: implement-issue
description: Implement or resume one named live issue or card, standalone or linked to a spec, RFC or plan.
metadata:
  forwards-to: implement-rfc
---

# Implement one issue

Resolve `implement-rfc` by name in the active installation and read its
SKILL.md. If the workflow or live issue is missing or ambiguous, surface the
specific blocker. Keep the selected installation and tracker.

Use its project resolution, engineering contract, selected recipe, and
verification and closeout procedure within the following issue boundary.
Carry the original issue identity, arguments, mandate and stop condition into
every assignment and continuation. These limits apply when the shared procedure
describes a whole milestone or pack. Use the resolved absolute source root and
the selected storage arguments for every shared helper.

1. Resolve the source checkout, selected tracker and writer using the shared
   workflow and consumer rules. For a Git board use `issue_board.py --repo-root
   ROOT inspect ID --body --json`. On an
   external tracker retain its native key and use only the selected adapter's
   supported operations.
   Reconcile ownership, eligibility, dependencies and any prior claim, review
   or command before editing.
2. Read the linked requirements and run `milestone_plan.py discover
   --repo-root ROOT --target ID --json` for a Git board,
   checking applicable RFC or spec links for additional constraints.
   With no applicable plan, use the selected tracker and the issue's approved
   checks. A standalone issue requires no parent.
   Hold writes while a binding is invalid, competing, stale or incomplete.
   For adopted work use a typed projection of the issue's authorized
   selectors in its actual milestone. Run `milestone_plan.py inspect
   --repo-root ROOT --target ID --milestone MILESTONE --projection FILE --json`.
   Save the binding with the issue checkpoint and compare it on resume. Use that
   checkpoint for issue work in place of the recipe's whole-milestone
   checkpoint. Preserve prerequisites, original exits and any narrower
   projection. Leave pack intake and plan changes outside this invocation.
3. Report a completed issue or another owner's active claim and stop.
   Resume your current valid claim. For a new eligible claim, use the selected
   writer's guards (`issue_board.py --repo-root ROOT claim ID` for Git).
   Implement the authorized change within the bound issue scope.
4. Verify the issue's approved checks on the exact candidate. Record actual
   evidence and finish just that issue through the selected tracker's guards
   (`issue_board.py --repo-root ROOT finish ID --acceptance FILE` for a project
   Git board). Honor the paired tracker and product commit procedure in personal mode.
   A partial projection or pending acceptance keeps the unfinished obligations
   open. Record the candidate, evidence, remaining checks and command state
   for recovery. Stop at this issue even inside a larger plan. Leave sibling
   cards, milestone exits, RFC status and successor selection to their own
   authorized workflow.
