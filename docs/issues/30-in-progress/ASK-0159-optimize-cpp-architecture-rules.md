---
schema: implement-rfc.card.v1
id: ASK-0159
title: Optimize cpp-architecture-rules
status: "In Progress"
rfcs: []
depends_on: []
metadata: {"baseline":"1bcc30c84c25e018160120d09d08c4d63c9e0eac","reservation":"docs/issues/_reservations/ASK-0159--ASK-0159--a74671676386.json","mandate_revision":1}
---

# Optimize cpp-architecture-rules

Standalone follow-up to [ASK-0151](../60-done/ASK-0151-cpp-architecture-rules-engine.md).
Scope is the canonical skill package and board evidence.

- AC1 measures the repeated CMake parsing workload on identical inputs before
  and after reusing a parse within a check. Include single-rule and C++
  controls and verify the number of parser calls without a timing threshold.
- AC2 preserves production rule behavior, ordered diagnostics, exit codes and
  prefilter behavior. Exercise the consumer gate through a linked skill in
  disposable roots, including success, violations and an incomplete check.
- AC3 makes discovery, view selection, prefilter requirements and debugging
  actionable. Verify both Qt include forms, ignored comments and literals, and
  the working sample gate.
