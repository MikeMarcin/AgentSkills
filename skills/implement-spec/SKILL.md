---
name: implement-spec
description: Build a whole spec to the end, from the package that author-spec wrote or from an accepted spec that isn't true yet. Also takes several RFCs or issues at once. Hands each RFC to implement-rfc and each loose issue to implement-issue.
---

# Implement a specification

Make a spec true. Its RFCs build it and their issues build each RFC, so your tools are the `implement-rfc` and
`implement-issue` skills. You find what is left, decide the order and who does it, and check what comes back. Starting this command is
permission for everything in its scope. Go from one RFC to the next without asking.

Load the `spec-toolkit-core` skill. `TOOLS` is its folder. If it isn't installed, say so, give
`mask bundle install agentskills/spec-toolkit` and change nothing.

## 1. Find the work

Follow **Start** in `TOOLS/references/work.md`. Then take what the user gave you:

| Given | The work is |
| --- | --- |
| A package | All of it. Check it, accept it and bring it in as in `TOOLS/references/packages.md` |
| A live spec | Each part that was accepted and isn't true yet, as in **Is this text accepted?** and **Say what is left** in `TOOLS/references/specs.md` |
| RFCs or issues | Only those |
| Nothing | The package or spec of this conversation. If several fit, ask which |

If the text isn't accepted, say so and stop. With explicit permission to build from a draft you can go on, and the draft stays a draft.

## 2. Get ready

1. Put the accepted text in place as in **Put an accepted change in place** in `TOOLS/references/specs.md`, with a notice for what isn't true yet.
2. Each check in the scope needs an issue that delivers it. Open issues count, with or without an RFC. For the rest write the RFC and its issues
   with the `author-rfc` skill, from the accepted text, and go on. Ask only if the text leaves a real choice to its owner.
3. Take the order from the plan, or from what depends on what.

Say in a few lines what you will build, in which order. Then start.

## 3. Hand out the work

An RFC goes to `implement-rfc`. An issue whose RFC isn't in the scope goes to `implement-issue`. Load that skill and follow it for that item, or have a
helper do so. The way of working from **Start** says how one item is worked. Who gets it is decided here:

- **One item, or the user chose `direct`:** do it in this session.
- **Several items:** start a fresh helper for each, such as `sdd-implementer`. It can edit, run commands and load skills, and starts no helpers of its
  own. It follows the item's skill under `direct`. Give it what **Hand over** in `TOOLS/references/work.md` lists, by path, and the item's stopping
  point. Don't do its engineering. If the host has no helpers, do the items here one after another.
- **Another strategy was chosen or saved:** pass it on unchanged, and let its recipe say who does what.

Work one item at a time. Items that don't depend on each other and don't change the same files can run at the same time, each in its own worktree, as
in **Lane Setup** and **Milestone Integration** of `TOOLS/references/pack-lifecycle.md`. You integrate them, one by one.

With an explicit `--strategy threaded`, pass that selection on unchanged. Its
coordinator uses a separate durable top-level thread and worktree for each eligible card. A
safety restriction stops all dispatch for human review. Never reassign denied work.

## 4. Check what comes back

After each item run the spec's checks that it delivers on the integrated version, where people use the result. A report that they passed isn't enough. Compare
the spec again as in **When the spec changes during work** in `TOOLS/references/specs.md`, and remove the part of the notice that is now true. If a check
fails, the item goes back to whoever did it.

An item that is blocked or waits for a person holds only what depends on it. Finish everything else first.

You are done when each check in the scope passed on the integrated version, with every required review, and no notice about it is left.
Otherwise report it as partial: what holds, what is missing and what would unblock it. Leave other promises, issues and RFCs alone.

On resume, recover the same checkout, tracker, strategy, accepted text, binding, open
checks, helpers and evidence first.
