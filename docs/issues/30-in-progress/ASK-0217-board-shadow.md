---
schema: "implement-rfc.card.v1"
id: "ASK-0217"
title: "Shadow the fleet and report against the gate"
status: "In Progress"
rfcs: ["RFC-ASK-0036"]
depends_on: ["ASK-0216"]
metadata: {"covers":["RFC-ASK-0036-AC10"]}
---

# Shadow the fleet and report against the gate

[RFC-ASK-0036](../../rfcs/RFC-ASK-0036-shadow-board-service.md#acceptance)

## Scope

Enroll BetterPullReview and AgentSkills, then the other projects. Each enrollment and every push needs owner scope. Resolve decision D3 before the window starts.

## Criteria

RFC-ASK-0036-AC10. A criterion shared with another card stays open until both parts pass.

## Verify

Classify every operation in the window. Report failed gate items as plainly as passed ones.

## Window

Started 2026-12-27 21:29 UTC with AgentSkills and BetterPullReview, from four environments: two Macs,
Windows and Linux. All of them run `implement-rfc` from 784c202. It ends no earlier than three
days later and not before 200 real operations. A change to how the service or its client
behaves starts it again.

Older worktrees that still carry an earlier `implement-rfc` do not report. Their board moves
would show up as unseen, which fails the gate, so update a worktree before using its board.
