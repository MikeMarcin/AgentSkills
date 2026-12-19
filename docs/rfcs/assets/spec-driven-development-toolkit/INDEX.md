# Proposal and issue index

Read the [overview](README.md), [canonical plan](milestone-plan.json) and [readiness record](DECISIONS.md#checks-and-confirmation). The [machine index](packet-index.json) lists paths and typed relationships. This is a draft catalog. All identities below are local to this pack.

| RFC | Status | Proposal | Criteria | Proposed closeout |
|---|---|---|---:|---|
| RFC-DRAFT-0001 | Proposed | [Start with one issue and keep the authored plan](rfcs/RFC-DRAFT-0001-issue-first.md) | 4 | [DRAFT-0004](issues/DRAFT-0004-close-issue-first.md) |
| RFC-DRAFT-0002 | Proposed | [Coordinate workers without moving Markdown files](rfcs/RFC-DRAFT-0002-shared-state.md) | 6 | [DRAFT-0009](issues/DRAFT-0009-close-shared-state.md) |
| RFC-DRAFT-0003 | Proposed | [Bring exact revisions to a human and recover the decision](rfcs/RFC-DRAFT-0003-attended-review.md) | 4 | [DRAFT-0012](issues/DRAFT-0012-close-attended-review.md) |
| RFC-DRAFT-0004 | Proposed | [Install AgentDocs in an unfamiliar repository](rfcs/RFC-DRAFT-0004-agentdocs.md) | 4 | [DRAFT-0016](issues/DRAFT-0016-close-agentdocs.md) |
| RFC-DRAFT-0005 | Proposed | [Find improvements and preserve useful experiments](rfcs/RFC-DRAFT-0005-improvement.md) | 3 | [DRAFT-0020](issues/DRAFT-0020-close-improvement.md) |
| RFC-DRAFT-0006 | Proposed | [Curate guidance and retrieve sealed evidence](rfcs/RFC-DRAFT-0006-curator.md) | 5 | [DRAFT-0025](issues/DRAFT-0025-close-curator.md) |
| RFC-DRAFT-0007 | Proposed | [Qualify the toolkit in stages and preserve a way back](rfcs/RFC-DRAFT-0007-adoption.md) | 3 | [DRAFT-0029](issues/DRAFT-0029-close-adoption.md) |
| RFC-DRAFT-0008 | Proposed | [Keep the existing external tracker and report its real capabilities](rfcs/RFC-DRAFT-0008-external-trackers.md) | 4 | [DRAFT-0033](issues/DRAFT-0033-close-external-trackers.md) |

## Work by authored milestone

Each row links to a Backlog card. Criterion numbers are local to the linked RFC. Closeouts cover the entire RFC. Milestone prerequisites and integrated exits live in the [generated view](MILESTONES.md).

### two-workers

Two workers can take a single issue from a portable draft through an exact review handback and find the evidence again.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0001](issues/DRAFT-0001-single-issue.md) | File one verifiable outcome without a pack | [RFC-DRAFT-0001](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | AC01 | — |
| [DRAFT-0005](issues/DRAFT-0005-allocate.md) | Resolve both intake paths to one stable Git locator | [RFC-DRAFT-0002](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | AC01, AC02 | — |
| [DRAFT-0006](issues/DRAFT-0006-claim.md) | Prevent two sessions from finishing one claim | [RFC-DRAFT-0002](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | AC03, AC04 | DRAFT-0005 |
| [DRAFT-0010](issues/DRAFT-0010-review.md) | Put an exact candidate in a human decision inbox | [RFC-DRAFT-0003](rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) | AC01, AC02 | — |
| [DRAFT-0011](issues/DRAFT-0011-handback.md) | Recover and search a handback from a fresh session | [RFC-DRAFT-0003](rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) | AC03, AC04 | DRAFT-0010 |
| [DRAFT-0007](issues/DRAFT-0007-edges.md) | Release only dependents whose evidence is satisfied | [RFC-DRAFT-0002](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | AC05 | DRAFT-0006, DRAFT-0011 |
| [DRAFT-0012](issues/DRAFT-0012-close-attended-review.md) | Closeout | [RFC-DRAFT-0003](rfcs/RFC-DRAFT-0003-attended-review.md#acceptance) | All | DRAFT-0010, DRAFT-0011 |
| [DRAFT-0026](issues/DRAFT-0026-pilot.md) | Demonstrate a two-worker handoff without chat | [RFC-DRAFT-0007](rfcs/RFC-DRAFT-0007-adoption.md#acceptance) | AC01 | DRAFT-0001, DRAFT-0005, DRAFT-0006, DRAFT-0007, DRAFT-0010, DRAFT-0011 |

### external-compatibility

An existing project or personal external tracker continues to work with the shared backend absent.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0030](issues/DRAFT-0030-tracker-selection.md) | Select the existing external tracker with no new service | [RFC-DRAFT-0008](rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) | AC01 | — |
| [DRAFT-0031](issues/DRAFT-0031-tracker-roundtrip.md) | Preserve mapped work and recovery on the external path | [RFC-DRAFT-0008](rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) | AC02, AC03 | DRAFT-0030 |
| [DRAFT-0032](issues/DRAFT-0032-tracker-capabilities.md) | Distinguish assignment from exclusive ownership | [RFC-DRAFT-0008](rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) | AC04 | DRAFT-0030 |
| [DRAFT-0033](issues/DRAFT-0033-close-external-trackers.md) | Closeout | [RFC-DRAFT-0008](rfcs/RFC-DRAFT-0008-external-trackers.md#acceptance) | All | DRAFT-0030, DRAFT-0031, DRAFT-0032 |

### compatible-intake

Existing and proposed skill names reach the same authored work, and operators can rehearse an authority change without double allocation.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0002](issues/DRAFT-0002-spec-entry.md) | Resume the same authored work under both command names | [RFC-DRAFT-0001](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | AC02, AC03 | — |
| [DRAFT-0003](issues/DRAFT-0003-amend.md) | Reconcile a finding without expanding active scope | [RFC-DRAFT-0001](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | AC04 | DRAFT-0001, DRAFT-0002 |
| [DRAFT-0004](issues/DRAFT-0004-close-issue-first.md) | Closeout | [RFC-DRAFT-0001](rfcs/RFC-DRAFT-0001-issue-first.md#acceptance) | All | DRAFT-0001, DRAFT-0002, DRAFT-0003 |
| [DRAFT-0008](issues/DRAFT-0008-switch.md) | Rehearse switching a legacy project without two writers | [RFC-DRAFT-0002](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | AC06 | DRAFT-0005, DRAFT-0006, DRAFT-0007 |
| [DRAFT-0009](issues/DRAFT-0009-close-shared-state.md) | Closeout | [RFC-DRAFT-0002](rfcs/RFC-DRAFT-0002-shared-state.md#acceptance) | All | DRAFT-0005, DRAFT-0006, DRAFT-0007, DRAFT-0008 |

### guidance

A maintainer can install AgentDocs alone and review a standing contract change beside code.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0013](issues/DRAFT-0013-install-docs.md) | Install and scaffold AgentDocs in an unrelated repository | [RFC-DRAFT-0004](rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) | AC01 | — |
| [DRAFT-0014](issues/DRAFT-0014-discover.md) | Explain the guidance selected for a path and task | [RFC-DRAFT-0004](rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) | AC02, AC03 | DRAFT-0013 |
| [DRAFT-0015](issues/DRAFT-0015-current-spec.md) | Review one standing contract in a normal change | [RFC-DRAFT-0004](rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) | AC04 | DRAFT-0014 |
| [DRAFT-0016](issues/DRAFT-0016-close-agentdocs.md) | Closeout | [RFC-DRAFT-0004](rfcs/RFC-DRAFT-0004-agentdocs.md#acceptance) | All | DRAFT-0013, DRAFT-0014, DRAFT-0015 |

### learning

An investigator can end a discovery pass or a focused experiment with a reusable, appropriately qualified result.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0017](issues/DRAFT-0017-discover-goal.md) | Leave a small issue trail from a bounded exploration | [RFC-DRAFT-0005](rfcs/RFC-DRAFT-0005-improvement.md#acceptance) | AC01 | — |
| [DRAFT-0018](issues/DRAFT-0018-optimize.md) | End an optimization when its declared rule fires | [RFC-DRAFT-0005](rfcs/RFC-DRAFT-0005-improvement.md#acceptance) | AC02 | — |
| [DRAFT-0019](issues/DRAFT-0019-results.md) | Recover a useful negative result or an unlanded win | [RFC-DRAFT-0005](rfcs/RFC-DRAFT-0005-improvement.md#acceptance) | AC03 | DRAFT-0018 |
| [DRAFT-0020](issues/DRAFT-0020-close-improvement.md) | Closeout | [RFC-DRAFT-0005](rfcs/RFC-DRAFT-0005-improvement.md#acceptance) | All | DRAFT-0017, DRAFT-0018, DRAFT-0019 |

### curation

A maintainer can review why a conclusion should change without losing the evidence behind it.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0021](issues/DRAFT-0021-curator-module.md) | Enable curation for configured files without requiring a handbook | [RFC-DRAFT-0006](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | AC01 | DRAFT-0013 |
| [DRAFT-0022](issues/DRAFT-0022-supersession.md) | Show a proposed correction with its evidence and scope | [RFC-DRAFT-0006](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | AC02 | DRAFT-0021, DRAFT-0014 |

### history

Historical evidence remains resolvable by stable ID after it leaves everyday search.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0023](issues/DRAFT-0023-volumes.md) | Resolve a stable historical link through a sealed LFS volume | [RFC-DRAFT-0006](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | AC03, AC04 | DRAFT-0021 |
| [DRAFT-0024](issues/DRAFT-0024-restore.md) | Prove a record can leave the working tree and return intact | [RFC-DRAFT-0006](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | AC05 | DRAFT-0022, DRAFT-0023 |
| [DRAFT-0025](issues/DRAFT-0025-close-curator.md) | Closeout | [RFC-DRAFT-0006](rfcs/RFC-DRAFT-0006-curator.md#acceptance) | All | DRAFT-0021, DRAFT-0022, DRAFT-0023, DRAFT-0024 |

### adoption-rehearsal

A team can select a subset or a complete preset and judge whether a real pilot is warranted.

| Card | Owned outcome | RFC | Criteria | Card prerequisites |
|---|---|---|---|---|
| [DRAFT-0027](issues/DRAFT-0027-preset.md) | Compose and remove the optional toolkit preset | [RFC-DRAFT-0007](rfcs/RFC-DRAFT-0007-adoption.md#acceptance) | AC02 | DRAFT-0004, DRAFT-0009, DRAFT-0012, DRAFT-0016, DRAFT-0020, DRAFT-0025, DRAFT-0026, DRAFT-0033 |
| [DRAFT-0028](issues/DRAFT-0028-placement.md) | Give the owner a measured placement and recovery decision | [RFC-DRAFT-0007](rfcs/RFC-DRAFT-0007-adoption.md#acceptance) | AC03 | DRAFT-0008, DRAFT-0026, DRAFT-0027 |
| [DRAFT-0029](issues/DRAFT-0029-close-adoption.md) | Closeout | [RFC-DRAFT-0007](rfcs/RFC-DRAFT-0007-adoption.md#acceptance) | All | DRAFT-0026, DRAFT-0027, DRAFT-0028 |
