---
id: "RFC-ASK-0034"
title: "Keep the existing external tracker and report its real capabilities"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Keep the existing external tracker and report its real capabilities

## Problem and grounded current behavior

A contributor can keep planning records outside a product repository. Installing a toolkit must not move those records into the product tree or require a new service. The [November source snapshot](assets/spec-driven-development-toolkit/SOURCE_MAP.md#external-tracker-audit) supports two storage modes, `project` and `personal`. The latter can bind a distinct Git tracker. It is the verified external tracker path. The saved source does not establish a hosted issue-provider list. `external_depends_on` links cross-repository prerequisites and says nothing about who runs the board.

## Proposed behavior and boundaries

### Respect the selected tracker

| Selection | Canonical text and workflow records | Writer for allocation, ownership and status | Claim guarantee |
|---|---|---|---|
| Existing project mode | Consumer-configured Git roots | Existing board and authorized integrator | Existing checkout and branch guards |
| Existing personal mode | Separate private Git tracker. Product changes stay in source. Machine-local operations live in the runtime root | Selected tracker board and tracker integrator | Existing paired-lane and revision guards |
| Additional external provider discovered in a consumer | Its documented identity and existing text and link contract | That provider under its existing permission model | Only the exact guarantee verified for the operation and scope |
| Opted-in shared backend | Git bodies in the selected authorized repository | Shared coordinator for the opted-in realm | Transactional only under the [shared contract](RFC-ASK-0028-shared-state.md) |

Storage location and coordination capabilities are distinct. The service is optional. Existing configurations select the existing writer without a new field, migration, SQLite dependency, background request or shadow board. Resolve the selected source repository first. Preserve explicit invocation overrides, remembered personal binding by Git common directory, otherwise project selection. A supplied tracker must agree with the binding and pair. Invalid configuration fails visibly without a fallback. Show effective project, source, workflow and runtime locations locally before a mutation. An invocation override cannot create a second authority over the same work set.

Retain current CLI entry points and results for setup, status, explicit clone association, private lane binding and reconciliation, validation, selection by RFC or area, queue, inspection, reservation, filing, guarded movement, claim, acceptance, parking for human review, finish, recovery and closeout. A read cannot secretly initialize a tracker. Mutation must honor the active pair, tracker-main reservation rules and exact revisions. Preserve the private claim and begin receipt before product edits, contributor commit adoption, explicit paths, privacy checks, durable two-repository recovery, and existing release and sync permissions. Tracker-only acceptance cannot publish product paths. No private IDs, URLs, source-to-tracker mapping, runtime paths or assignments may leak into product diffs, logs intended for publication or public artifact exports.

### Preserve identity in both directions

Route both portable intake and ad hoc filing through the selected writer. Reuse its native ID and reservation mechanism. Store the mapping from original pack identity and typed placeholder, or the durable single-filing identity, to the project, tracker identity, immutable native issue key, canonical link where available, and live local ID where needed. Keep provider keys opaque. Do not force them into a v1 card ID. Use an access-controlled mapping beside the existing import receipt when the native format has no field. Never infer identity from a title, URL alone or a matching numeric suffix. Preserve already-bound external items, links, native status vocabulary, dependencies and unresolved handoffs. The coordinator never mirrors an external claim.

Keep supported import, export and re-intake behavior, including original provenance, typed remaps, stable milestone identity and resolution from the live target. A new single issue can be referenced in a later export without forcing a new pack just to file it. On authorized round trips preserve links and keys within the permitted audience. For restricted exports omit private fields using a declared redaction or refuse a lossy transfer. Use stable opaque references with a private resolver when available. Do not silently flatten unknown status or unsupported relationships. If a provider has no export path, expose that limit and retain the existing usable operations.

### Report what is possible

Offer a read-only capability view through the chosen adapter. For each operation report supported, unsupported or unknown, its scope and whether the current principal can use it. Cover select, inspect, search, allocate/create, link, import, export, dependency checks, claim, conditional reassignment, transitions, review evidence, finish, recovery, idempotent retry and offline behavior. Distinguish provider-assigned ownership, advisory coordination and enforced atomic exclusion. A successful list or assignment never proves cross-machine exclusion. Verify stronger guarantees against the selected version and configuration. An unknown or unsupported atomic guarantee prevents an exclusive automation request. Keep ordinary supported workflows available with their actual semantics.

After an ambiguous external create or transition, inspect the provider's durable ID, operation reference and current state first. Use native idempotency when supported. Without it, reconcile uncertain outcomes and present unresolved duplicates for a decision. Never retry blindly, allocate a substitute ID or silently fail over to SQLite. If a multi-item import cannot be atomic, report partial progress with stable per-item receipts, block incomplete dependent work and resume only missing items. Never advertise one database transaction for independent systems.

## Decision

Keep existing storage, providers and tracker permissions by default. Use a backend-specific integration contract, with no new provider prerequisite. Inventory any additional installed provider during an authorized intake. The [compatibility exercise](assets/spec-driven-development-toolkit/TRACKERS.md) is required for changing that path. The external mode can be selected and verified independently of the shared pilot.

## Acceptance

- **RFC-ASK-0034-AC01** — Use the original project and personal entry points with no coordinator installed. Verify explicit override, remembered selection, a distinct tracker, an unmodified product tree during board actions and refusal of wrong pair or malformed binding.
- **RFC-ASK-0034-AC02** — Drive a private fixture through reservation, plan mapping, queue, claim, partial human acceptance, interruption and recovery. The tracker retains the actual source revision and private details stay outside product history.
- **RFC-ASK-0034-AC03** — Round-trip an authorized pack and a mid-work issue through each supported export path. Original and native IDs, links, dependency facts and milestones resolve once. An unsupported or lossy path reports its limit.
- **RFC-ASK-0034-AC04** — Compare a conditional writer, an advisory assignment and an unknown or read-only adapter. Only the proven scope advertises atomic claims. A lost reply creates no duplicate or second writer.

## Work and implementation handoff

- [ASK-0193](../issues/60-done/ASK-0193-tracker-selection.md) · Select the existing external tracker with no new service
- [ASK-0194](../issues/30-in-progress/ASK-0194-tracker-roundtrip.md) · Preserve mapped work and recovery on the external path
- [ASK-0195](../issues/30-in-progress/ASK-0195-tracker-capabilities.md) · Distinguish assignment from exclusive ownership
- [ASK-0196](../issues/10-backlog/ASK-0196-close-external-trackers.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
