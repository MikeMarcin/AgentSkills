---
schema: "implement-rfc.card.v1"
id: "ASK-0147"
title: "Update stale attended-review prose assertion in test_execution_strategy.py"
status: "Backlog"
rfcs: []
depends_on: []
---

# ASK-0147: Update stale attended-review prose assertion in test_execution_strategy.py

`skills/implement-rfc/tests/test_execution_strategy.py::StrategyTests::test_attended_review_is_a_watched_fresh_context_boundary` fails against current `attended-review` / `implement-rfc` prose (expecting `'start its loopback HTML server'` and `'keep one Codex tool call pending in a qualified runtime'`).

This failure predated `RFC-ASK-0022` / `ASK-0146` and was kept out of scope there. Align the test with the current hosted/local `attended-review` and driver-wait contract in a focused follow-up slice.
