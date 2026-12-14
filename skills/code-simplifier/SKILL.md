---
name: code-simplifier
description: Review or simplify a recent diff when asked for a behavior-preserving cleanup.
---

# Simplify a diff

Default to the requested code, recent diff or current task's edits. Preserve unrelated
changes. For review alone, report the smallest useful change without editing.

Trace the behavior before collapsing branches or extracting helpers. Check
evaluation order, side effects, error handling, resource lifetime and externally
visible output. Keep boundaries that express domain rules or isolate effects.
Prefer local idioms and leave clear code alone.

Exercise the affected paths, including a failure case where behavior could
diverge. Report what got simpler and what you couldn't verify.
