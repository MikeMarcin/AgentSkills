---
name: implement-spec
description: Implement or resume an approved standing specification change, including its adopted plan.
---

# Implement a specification

Deliver one accepted change to a spec and stop when it holds. It needs no RFC.

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

1. Follow **Start** in `TOOLS/references/work.md`.
   A spec isn't a plan target. Look for a plan only through an issue or RFC in the scope.
2. Identify the accepted change: the spec's path, the base version, the exact
   wording, its checks and who accepted it. Follow **Is this text accepted?** in
   `TOOLS/references/specs.md`. If it isn't accepted, say so and stop.
   Explicit permission to build from a draft lets you go on, and the draft stays a draft.
3. Follow **Put an accepted change in place** there. Integrate the text together with the
   code, or ahead of it with a notice.
4. Do the work in the selected way. Use the issues or plan already in the scope, one
   issue at a time as in **One issue**. Create issues only if the project requires them
   or the user asks, and link them to the checks they deliver.
5. Compare the spec again before accepting each result and before you finish, as in
   **When the spec changes during work**.
6. The change holds when each of its checks passed on the integrated version, with
   every required review, and no notice about it is left. Otherwise report it as
   partial, with what is missing. Leave other promises, issues and RFCs alone.

On resume, recover the same checkout, tracker, strategy, accepted text, binding, open
checks and evidence first.

With an explicit `--strategy threaded`, pass that selection on unchanged. Its
coordinator uses a separate durable top-level thread and worktree for each eligible card. A
safety restriction stops all dispatch for human review. Never reassign denied work.

If the user gives this command an issue ID, deliver just that issue: follow **Start**, then **One issue**.
