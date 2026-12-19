---
schema: "implement-rfc.card.v1"
id: "ASK-0201"
title: "Browse standing specifications in the selected checkout"
status: "Done"
rfcs: []
depends_on: []
metadata: {"origin":"Spec browsing follow-up","criterion_coverage":["AC01","AC02","AC03"]}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"2bc82d1325b549cbf98d8d74cb7af7b469c37216","evidence":{"kind":"observation","detail":"Current contracts list by path with their scope, tasks, status, digest and title. Literal search and exact detail lookup passed in the installed standalone and upgraded toolkit fixtures. The selected contract exposes local ADR, issue and RFC links. Historical and unclassified candidates require explicit inclusion."}},{"criterion":"AC02","outcome":"pass","revision":"2bc82d1325b549cbf98d8d74cb7af7b469c37216","evidence":{"kind":"observation","detail":"All 18 AgentDocs tests passed, including ten browsing tests. They covered two projects sharing a link, a Git revision with a different working tree, missing and duplicate registrations, stale anchors, broken links and no document execution. A missing registry remains distinguishable from an empty registry. All six guarded live files were unchanged."}},{"criterion":"AC03","outcome":"pass","revision":"2bc82d1325b549cbf98d8d74cb7af7b469c37216","evidence":{"kind":"observation","detail":"All 14 evaluation runner tests passed. The eleven-skill bundle has 70 routing cases, 45 task cases, 11 decisions and 31 catalog prompts. The updated AgentDocs skill passed quick validation and the bundle has no broken skill links. After an initial local fetch timeout, the isolated MASK fixture used a 90-second Git deadline and passed upgrade, standalone and removal checks. No live model evaluation or consumer deployment."}}]
---

# Browse standing specifications in the selected checkout

- AC01. List and search standing specs, inspect a selected contract with
  scope, status and source, and distinguish historical from current guidance.
- AC02. Support a checkout and a selected Git revision without writes.
  Surface missing, ambiguous and stale evidence safely.
- AC03. Document the browsing workflow and exercise it through the toolkit,
  including routing evaluations and disposable project fixtures.
