---
name: implement-spec
description: Implement or resume an approved standing specification change, including its adopted plan.
metadata:
  forwards-to: implement-rfc
---

# Implement a specification

Resolve `implement-rfc` by name in the selected installation. Follow its
SKILL.md, including **Specification targets**, with the original target,
arguments, authority and stop conditions. If missing or ambiguous, report
the unresolved workflow and leave the installation unchanged.

Compare the approved diff and base revision with the live source. Reconcile
drift that changes the requested behavior before editing. Resume with the
same checkout, tracker, configuration, strategy, binding, outstanding checks
and evidence. A standalone spec requires no parent RFC.

Use `implement-issue` for one live issue. An explicit legacy
`implement-spec` invocation with an issue ID still forwards the selected
issue through the same workflow and keeps its authorized scope.
