---
name: writing-for-agents
description: Write or review skills, AGENTS.md, CLAUDE.md, GEMINI.md and role prompts for reliable agent behavior.
---

# Writing for agents

Start with a concrete request. What would a capable agent get wrong without
this instruction? Keep the local convention, hidden dependency, unusual failure
mode or decision that changes its next action. Delete advice that merely asks
the agent to do its job well.

For a skill, check [package and invocation rules](SKILL-MECHANICS.md) before
changing discovery, layout or companion dependencies.

## Put instructions where they matter

- **Always loaded** — Give a skill description or repository pointer one
  recognizable trigger per distinct task. Use language users actually type.
  Test it against a nearby request that should go elsewhere.
- **Shared steps** — Keep the decisions common to every path together. State
  a prerequisite before the action it governs. Give each consequential step
  an observable finish condition. “Compare each exported row to its source”
  catches omissions that “check the export” can miss.
- **Conditional details** — Name the operation and its target together, as in
  “Before importing a pack, read `references/import.md`.” Keep recovery steps
  off the ordinary path. Split when a real branch can skip the material.
  A second file read every time adds work.

Keep each rule next to its exceptions and give it one authoritative home.
Prefer stating desired behavior positively; reserve bare prohibitions for hard
authority or side-effect guardrails and pair them with the allowed path. Use
existing commands, schemas and configuration for discoverable facts. Document
the reason behind a surprising default or a check the tool cannot perform.
State who may publish, delete or change external state at the point of action.
Preserve exact limits, known uncertainties and required evidence even when
shortening the text.

## Test the instructions

Trace realistic requests through the rendered instructions. Include a common
case and a branch where a wrong decision matters, such as status versus apply,
or resume after partial failure. Check the next action, the observable result
and which effects must remain absent. A keyword match alone proves little.

Count what each path actually reads, including required references, repository
instructions and generated role prompts. If the agent misses a rule, first
fix its trigger or placement. Add detail only when a concrete failure warrants it.
