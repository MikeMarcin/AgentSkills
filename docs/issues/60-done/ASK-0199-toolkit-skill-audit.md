---
schema: "implement-rfc.card.v1"
id: "ASK-0199"
title: "Improve skill selection, handoffs and evaluation across the specification toolkit"
status: "Done"
rfcs: []
depends_on: []
metadata: {"origin":"Specification toolkit skill audit","criterion_coverage":["AC01","AC02","AC03"]}
acceptance: [{"criterion":"AC01","revision":"c79529f308b434c79dca8c3fd589c1c924d231c9","outcome":"pass","evidence":{"kind":"observation","detail":"During implementation all 87 focused workflow tests passed, including two-consumer authoring, individual filing before and after commits, adopted-plan resume, offline handback and station status. Two isolated consumers exercised draft, context, Curator, measurement and manifest examples with unchanged linked payloads. The old installation check depended on capitalization. At c79529f it compares against the selected Git revision. MASK migrated the RFC bundle without removals, tested six standalone selections and removed the toolkit while preserving an independent selection. All six guarded live files were unchanged."}},{"criterion":"AC02","revision":"c79529f308b434c79dca8c3fd589c1c924d231c9","outcome":"pass","evidence":{"kind":"observation","detail":"All eleven entry points passed quick_validate.py. The bundle stats report no broken local links. Against eaba457 the combined entry files fell from 27887 to 25441 bytes. Guide lookup went from 4449 to 2504 bytes and discovery with its note from 5089 to 3616. The two spec authoring entries together grew from 4361 to 4397 bytes to distinguish artifact handoffs. These are source sizes, not measured model costs."}},{"criterion":"AC03","revision":"c79529f308b434c79dca8c3fd589c1c924d231c9","outcome":"pass","evidence":{"kind":"observation","detail":"The bundle and companion-read controls failed before the runner change. All 14 offline runner tests now pass, including blind export, matching keys, scoped scoring and refusal of wrong or missing reads. The bundle has 64 routing, 42 task and 11 decision cases plus 29 catalog-routing prompts. No live model comparison, publication, external toolkit execution or deployment was performed."}}]
---

# Improve skill selection, handoffs and evaluation across the specification toolkit

Audit the eleven skills selected by the specification toolkit. Preserve
existing commands, installation, project settings and workflow authority.

## Acceptance

- AC01. Distinguish drafting, filing, implementation, interview, status and
  human review. Exercise representative handoffs and recovery in fixtures.
- AC02. Load conditional instructions only where useful. Validate entry
  points and links and compare common paths with the prior version.
- AC03. Improve the matching evaluation suites. Verify bundle selection,
  blind exports and detection of missing and unnecessary companion reads.
  Keep model performance claims separate from offline checks.
