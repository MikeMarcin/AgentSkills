---
id: "RFC-ASK-0030"
title: "Install AgentDocs in an unfamiliar repository"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Install AgentDocs in an unfamiliar repository

## Problem and grounded current behavior

A new repository needs a way to find the guidance that applies to a change. It should not inherit another project's terminology, build layout or entire handbook. In the [AITO snapshot](assets/spec-driven-development-toolkit/SOURCE_MAP.md#agentdocs-and-evidence), deterministic discovery, validation and a local repository index already exist. Tool-relative configuration and project registries tie those functions to a specific tree. The saved RFC register also calls the earlier broad documentation family rejected. Extract the useful mechanisms without reviving that scope.

## Proposed behavior and boundaries

### Install locally

Provide a standalone AgentDocs package and CLI with an explicit repository root, a versioned local configuration and generic defaults. A project can adopt it with no planner, account, service, skill manager, tracker, Curator, LFS or upstream checkout. Optional project adapters may supply scope registries and extra checks. Keep AITO's build and inventory rules inside its adapter. Offer a MASK binding without making it the installation mechanism for everyone.

A scaffold preview lists only missing or conflicting files, explains the purpose of each, and can be applied on explicit request. Reuse existing `AGENTS.md` and chosen documentation roots. Create the smallest purpose, hazard and verification instructions that change a decision. Do not copy private handbooks, replace authored content, create vendor-specific trees, install hooks automatically or force every scope to have its own file. Running the same scaffold twice leaves no additional diff.

### Ask for context

Given a path, task and selected revision or working tree, return a bounded list of current instructions and optional standing specs with the reason each matched, inherited scope, source path and section, revision or dirty content identity and any missing context. Apply declared repository constraints first. More specific applicable guidance may narrow them. Suppress unrelated task sections. Report contradictory instructions with both sources and leave the disputed action unresolved. Treat an unclassified document as a candidate for review. Age, filename order and a search hit cannot establish currency.

Use ordinary Git files and ignore build output, vendor material, transient caches and history payloads. Keep the index optional, ignored and disposable, keyed to repository, worktree, configuration and source identities. Fall back to bounded direct reading when it is missing or stale. Validation reports broken local links, escaped paths, obsolete source anchors, changed provenance, conflicts and exceeded configured budgets with the shortest actionable location. It never executes a command from a document or follows an external link. Flag changed evidence for review without concluding that the prose is wrong.

### Change the contract with the work

A standing spec states the effective behavior at the selected revision. It may live in the team's existing docs tree and be registered in AgentDocs. When behavior changes, present the proposed Markdown diff beside the code and tests. On a branch show it as proposed relative to the target. The integrated revision determines when it becomes current there. Keep consequential rationale and rejected tradeoffs in a linked ADR. A historic RFC is still the proposal at its original revision. Avoid a separate delta language or generated source of truth. A code-only change with no contract impact may record that reason without manufacturing a spec.

## Decision

Keep discovery and validation in core. [Curator](RFC-ASK-0032-curator.md) uses a read-only source description from core when enabled. Core can read ordinary current files and report stable historical references without loading Curator or fetching history.

## Acceptance

- **RFC-ASK-0030-AC01** — Install on a small non-AITO repository and a multi-project fixture. Preview twice, apply once, rerun and verify no overwritten instructions, unrelated files, required service or archive dependencies.
- **RFC-ASK-0030-AC02** — For one path and two tasks, show the exact applicable sources in a fresh worktree and after an uncommitted edit. A conflicting rule exposes both authorities and an old cache cannot override the files.
- **RFC-ASK-0030-AC03** — Introduce a broken local target and a changed source anchor. Focused validation identifies each location and executes no document command. A legitimate branch update clears the finding after review.
- **RFC-ASK-0030-AC04** — Review a contract change as one ordinary Markdown diff with its code. A checkout of the previous revision still describes the previous behavior, and a linked ADR explains the choice.

## Work and implementation handoff

- [ASK-0176](../issues/30-in-progress/ASK-0176-install-docs.md) · Install and scaffold AgentDocs in an unrelated repository
- [ASK-0177](../issues/10-backlog/ASK-0177-discover.md) · Explain the guidance selected for a path and task
- [ASK-0178](../issues/10-backlog/ASK-0178-current-spec.md) · Review one standing contract in a normal change
- [ASK-0179](../issues/10-backlog/ASK-0179-close-agentdocs.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
