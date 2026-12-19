---
schema: "implement-rfc.card.v1"
id: "ASK-0198"
title: "Name the discovery skill improve and define the shared toolkit boundary"
status: "Done"
rfcs: []
depends_on: []
metadata: {"origin":"Toolkit naming follow-up","criterion_coverage":["AC01","AC02","AC03"]}
acceptance: [{"criterion":"AC01","revision":"36e8960b823375d8bffd42341941bd16ea253c49","outcome":"pass","evidence":{"kind":"observation","detail":"The new catalog and measurement checks failed on the old name. All 12 catalog tests, 3 experiment tests and the adapter test now pass. The renamed skill gives distinct discovery, trial and lookup examples. The adapter accepts improvement.result.v1 and rejects a renamed schema. Source validation passed."}},{"criterion":"AC02","revision":"36e8960b823375d8bffd42341941bd16ea253c49","outcome":"pass","evidence":{"kind":"observation","detail":"MASK 0.3.0 upgraded the toolkit from 844bc61 with one replacement, no other removals and 11 working links. A prior trial and review remained readable with identical digest, policy and project settings. The separate manual migration passed after dropping an unsupported offline flag from the test runner's uninstall call. The RFC migration from eb4066b retained all five bindings. Six standalone installs passed. Both successful runs left the six guarded live files unchanged. No running host reload was tested."}},{"criterion":"AC03","revision":"36e8960b823375d8bffd42341941bd16ea253c49","outcome":"pass","evidence":{"kind":"observation","detail":"CONTRIBUTING.md defines spec-toolkit-core and distinguishes the library from installed commands. The offline validator and plan adoption import the same contract. The plan example, linked adoption and resume, and forwarding checks passed. MASK reports flat bundles. Package extraction and configuration moves remain separate."}}]
---

# Name the discovery skill improve and define the shared toolkit boundary

Use an action for the discovery and optimization skill. Keep recorded trials
readable. Distinguish the shared infrastructure from the public commands.

## Acceptance

- AC01. Expose `improve` in the catalog, evaluations and toolkit. Verify
  discovery guidance, trial evaluation, retrieval and measurement preview
  with the existing `improvement.result.v1` format.
- AC02. Verify a disposable upgrade from the previous toolkit and a standalone
  install. Keep every RFC binding, project settings and existing evidence.
- AC03. Record the agreed `spec-toolkit-core` name and responsibilities.
  Distinguish current installation paths from future packaging work.
