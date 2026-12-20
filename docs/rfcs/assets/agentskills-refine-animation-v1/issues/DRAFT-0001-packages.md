---
schema: "implement-rfc.card.v1"
id: "DRAFT-0001"
title: "Isolate the two portable skill packages"
status: "Backlog"
rfcs: ["RFC-DRAFT-0001"]
depends_on: []
metadata: {"primary":["AC01"]}
---

# Isolate the two portable skill packages

## Scope and acceptance

[RFC-DRAFT-0001](../rfcs/RFC-DRAFT-0001-portable-motion.md#acceptance) · AC01 · [Working detail](../design/WORKSHEETS.md) · [Plan](../milestone-plan.json)

Own the canonical package boundaries, catalog entries and explicit profile resolution in AgentSkills. Keep helpers local to the owning skill. Leave the manager and consumer repositories untouched.

## Verification

Validate each package using the current MASK package check. Run each through a linked consumer from a different working directory. Switch between two roots and verify profile isolation. Remove the selected profile and require an explicit local context or a safe refusal.

## Evidence to return

Record package discovery, matched frontmatter, relative asset resolution and the missing-context outcome.
