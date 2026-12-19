---
name: implement-spec
description: Implement an approved standing spec change or work on a standalone issue, including resuming its adopted plan.
metadata:
  forwards-to: implement-rfc
---

# Implement a specification or issue

Resolve `implement-rfc` by name in the selected installation. Follow its
SKILL.md, including **Specification targets**, with the original target,
arguments, authority and stop conditions. If missing or ambiguous, report
the unresolved workflow and leave the installation unchanged.

For a spec change, compare the approved diff and base revision with the live
source. Reconcile drift that changes the requested behavior before editing.
For an issue, start from its live ID. Neither requires a parent RFC.
Resume with the same checkout, tracker, configuration, strategy, binding,
outstanding checks and evidence. Never switch writers on a failed lookup.
