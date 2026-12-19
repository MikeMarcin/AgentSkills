---
id: "RFC-ASK-0031"
title: "Find improvements and preserve useful experiments"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Find improvements and preserve useful experiments

## Problem and grounded current behavior

“Improve this area” and “reduce receiver time under this workload” have different stopping conditions. A change may be worth remembering even if it was never committed. A failed idea may become worth trying after a workload or implementation changes.

The [historical benchmark](assets/spec-driven-development-toolkit/evidence/REFERENCE-CASES.md#receiver-result) contains useful sample series and code fingerprints. Its follow-up describes a changed implementation. A bare speedup or an undated warning would lose essential context.

## Proposed behavior and boundaries

### Goal-led discovery

Capture the goal, allowed area and changes, evidence to examine, time or effort budget and a stopping condition. During exploration, keep short breadcrumbs for observations that explain a decision. Promote an observation to an ordinary issue when it has a distinct useful outcome, check and ownership boundary. Include what exposed it, reproduction or evidence, expected benefit and disposition. Link duplicates to existing issues. Fix only work covered by the current mandate. Offer larger changes as follow-ups. Stop at the agreed boundary and report what changed, what was ruled out and what deserves a separate decision. Tiny trials can stay in a working note.

### Focused optimization

Before changing code, agree on the workload and dataset, hardware and build, metric and units, statistic, baseline and source revision, target, correctness and resource guardrails, comparison procedure and stop rule. Mark unknowns and collect a comparable baseline before claiming an improvement. A target includes a direction and tolerance. Set a maximum cost or trial budget and state how noisy or inconclusive results are treated. A measurable win that violates a guardrail is a rejected candidate. Stop on the first qualified target, budget exhaustion or a defined futility threshold. Changing a target after seeing results requires a new brief linked to the original.

Retain a compact, searchable record for material wins, credible dead ends and consequential inconclusive trials. Include stable ID, topic, hypothesis, change, source revision or base and patch identity, conditions, samples or resolvable evidence, effect, dispersion, guardrail results, decision, applicability and a concrete retest trigger. Record measurement, human review, commit and landing separately, with unknown states allowed. Preserve exact revision evidence for work that never lands. Missing historical fields remain unknown. A later integration receipt may add a fact without rewriting the measurement. Avoid one card per run.

### Find it again

Keep plain, locally readable evidence files with a public record shape. Search by workload, topic and conditions without requiring a chat, issue or tracker. Present incompatible or superseded results as history with the reason. A current recommendation must cite applicable evidence and a reviewed current source. Optional adapters can project review exports, link follow-ups or resolve archived records. The [brief examples](assets/spec-driven-development-toolkit/BRIEFS.md) show both workflows and a negative result.

## Decision

Keep the two entry paths lightweight and independent of a particular product or team's nickname. Share evidence fields so an experiment discovered during a broad pass can continue with its own bounded brief.

## Acceptance

- **RFC-ASK-0031-AC01** — A bounded discovery exercise finds a duplicate and a new improvement. Only the independent outcome becomes a new issue, with its source and disposition. The original scope and stop condition hold.
- **RFC-ASK-0031-AC02** — Run the declared comparison against an unchanged baseline. Reject a faster result that breaks a guardrail and stop at the specified limit even when the target remains unmet.
- **RFC-ASK-0031-AC03** — Retrieve a useful failure and a material uncommitted result by workload alone. Show source identities, conditions and retest triggers. A new landing receipt changes only the corresponding lifecycle fact.

## Work and implementation handoff

- [ASK-0180](../issues/30-in-progress/ASK-0180-discover-goal.md) · Leave a small issue trail from a bounded exploration
- [ASK-0181](../issues/10-backlog/ASK-0181-optimize.md) · End an optimization when its declared rule fires
- [ASK-0182](../issues/10-backlog/ASK-0182-results.md) · Recover a useful negative result or an unlanded win
- [ASK-0183](../issues/10-backlog/ASK-0183-close-improvement.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
