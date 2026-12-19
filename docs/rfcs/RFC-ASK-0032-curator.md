---
id: "RFC-ASK-0032"
title: "Curate guidance and retrieve sealed evidence"
status: Implementing
metadata: {"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
---

# Curate guidance and retrieve sealed evidence

## Problem and grounded current behavior

Yesterday's correct guidance can contradict today's implementation. A failed experiment can save time later, yet become misleading if it appears as a current rule. The [two reference cases](assets/spec-driven-development-toolkit/evidence/REFERENCE-CASES.md) expose both errors. AITO's existing local checks and ignored index supply useful inputs. They do not by themselves establish a deployed archival workflow.

## Proposed behavior and boundaries

### Choose an optional AgentDocs module

| Option | Standalone adoption and reuse | Configuration and operating cost |
|---|---|---|
| Built into core | Everyone gets one install, including repositories that only need a link checker. Non-document evidence tends to inherit handbook assumptions. | One configuration, but core support and tests inherit archive codecs, history policy and failure modes. |
| **Opt-in AgentDocs module** | The core works alone. The module can read plain files or exported reviews with no generated documentation tree. | Reuse root resolution and provenance rules. Load only selected adapters and archive dependencies. No daemon or second project registry. |
| Independent tool | Attractive for users who want only history or need an independent release cycle. | Requires another installation, root and trust policy, compatibility tests and configuration ownership from the start. |

Choose the module for the first release. The [decision note](assets/spec-driven-development-toolkit/ADR.md) records the extraction test. AgentDocs owns root selection, exclusions and the small source descriptor. The module owns its namespaced policy, input selectors, evidence mappings, volume thresholds, review and retention settings. A team using only review history may give it plain paths and a minimal root configuration. It requires no AgentDocs scaffold, tracker or Hub account. Consumers own local locations, credentials and access. Core never imports the module. Optional readers project records through the same descriptor and do not mutate their origin.

### Propose a change to what readers see

Classify a record by its stable identity, version, subject, provenance, conditions, evidence and scope. A **current** claim cites a selected contract and applicable supporting sources. **Historical** evidence remains true of its recorded experiment or decision. A **superseded** claim names its replacement, effective revision, scope and reason. A supersession can be partial. If two claims conflict outside the proven overlap or provenance is insufficient, report the conflict and propose review. Neither age, a closed card nor a confident phrase decides truth.

The module produces a reviewable diff with old and proposed statements, paths, line or section, source identities, changed conditions, impact, incoming links, replacement record and rollback. A maintainer accepts or edits it through ordinary review. Compare source identities again before applying. Reject a stale proposal and detect supersession cycles. A stable result is idempotent. Do not silently rewrite the prior claim, decision, verdict, raw result or standing spec. Negative trials keep the tested revision, limits and a retest condition. Until physical retirement, mark history and isolate it from default AgentDocs selection. Ordinary `rg` may still see loose files during grace.

### Seal immutable volumes

Measure loose files first. Group **eligible historical evidence only** by project and access boundary, by period and/or a configured size cap. Close on the first applicable boundary. Isolate or defer an oversized record visibly. Use a lossless compressed format in Git LFS. Test 7z as a candidate for compression, extraction cost, dependency footprint and cross-platform availability. Record the actual format and version per volume. Keep current contracts, needed guidance, active cards, undelivered reviews and unresolved evidence dependencies loose. Never include secrets or change the audience by archiving.

Keep a small, versioned Git catalog under an ignored-by-normal-search path such as `.history/catalog.json`, with LFS pointers under `.history/volumes/`. Apply skip-download behavior to those payloads only. Check an ordinary clone with archive downloads skipped. Exclude archive paths from default guidance and indexing. Do not put historical prose, conclusions or search extracts in a visible manifest. Include only identity, neutral routing metadata, access scope, period, format, counts, digests and record-to-volume routing. Put original repository-relative paths, source revision, record versions, byte sizes, per-member digests, applicability, links and supersession evidence inside the sealed manifest.

Stable references such as `record:sample/result-17@1` address a logical version, independent of its current volume or backing store. A versioned lookup must never silently return replacement bytes. Resolve an old path through a path-and-revision alias where needed. An unversioned lookup shows available versions and supersession. Keep moved links resolvable after repack or a later storage change. Keep previous catalog generations and volumes available for rollback.

### Search and retire safely

An explicit history query first filters the catalog by authorized scope and available routing fields. When free text cannot narrow it, show the likely download cost, allow a bounded scan and disclose unsearched or unavailable volumes. Fetch selected objects to an isolated cache **outside** the checkout, verify the volume and member digests and inspect only safe, bounded members. Refuse absolute paths, traversal, symlinks, duplicate destinations and oversized expansion. Return evidence with source, revision and applicability marked historical. A missing payload gives an actionable incomplete result, never a false empty answer. Respect the same access boundary on retrieval and cache reuse.

A dry run lists each candidate, why it is eligible, estimated bytes, current references, proposed redirects and restore destination. Seal and publish the verified volume and catalog first. Fetch from a second clean client, verify every member and restore outside the tree to compare bytes. Repair inbound links and check existing resolvers. Keep originals through a reviewed, explicitly configured grace period. Missing settings or unsettled decisions disable removal. After grace recheck hashes, references and pending work, then offer **a separate reviewable Git diff** removing only verified historical copies. Preserve source paths in the manifest. Roll back by restoring exact bytes at original paths, refusing to overwrite changed content, and reverting catalog or link changes as appropriate.

This changes current checkout contents. It does not shrink prior Git history. Record loose and compressed bytes, pointer and catalog size, transferred bytes, search and restore times and failure rates before considering a NAS tier, full-text index or another storage scheme. No vector search or history rewrite is required.

## Acceptance

- **RFC-ASK-0032-AC01** — Run AgentDocs without the module and the module with ordinary paths, then add one read-only review input. Core behavior and the source records stay unchanged. No tracker or service is needed.
- **RFC-ASK-0032-AC02** — Compare an older negative backend claim with a newer optional implementation and a still-valid old rule. Only the contradicted scope becomes superseded. Applying a stale proposal or introducing a cycle fails.
- **RFC-ASK-0032-AC03** — Using a period boundary and a size boundary, produce immutable, separately scoped volumes and a minimal catalog. In a clean checkout with downloads skipped, the historical sentinel is absent from ordinary search after retirement.
- **RFC-ASK-0032-AC04** — Find the historical receiver result without an ID or chat and resolve the exact original version after repacking. Partial, missing, unsafe and corrupt archives cannot masquerade as verified evidence.
- **RFC-ASK-0032-AC05** — During grace, after source drift and with a broken inbound reference, retirement refuses. After verified removal, restore exact paths and bytes without overwriting a newer file. Report the measured cost.

## Work and implementation handoff

- [ASK-0184](../issues/30-in-progress/ASK-0184-curator-module.md) · Enable curation for configured files without requiring a handbook
- [ASK-0185](../issues/10-backlog/ASK-0185-supersession.md) · Show a proposed correction with its evidence and scope
- [ASK-0186](../issues/10-backlog/ASK-0186-volumes.md) · Resolve a stable historical link through a sealed LFS volume
- [ASK-0187](../issues/10-backlog/ASK-0187-restore.md) · Prove a record can leave the working tree and return intact
- [ASK-0188](../issues/10-backlog/ASK-0188-close-curator.md) · Closeout

Use the [canonical milestone plan](plans/spec-driven-development-toolkit/milestone-plan.json) and [implementation entrypoint](assets/spec-driven-development-toolkit/IMPLEMENTATION_PROMPT.md). See [decisions and readiness](assets/spec-driven-development-toolkit/DECISIONS.md) before selecting work.
