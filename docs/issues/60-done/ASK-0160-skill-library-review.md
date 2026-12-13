---
schema: implement-rfc.card.v1
id: ASK-0160
title: Review and streamline the canonical skill library
status: "Done"
rfcs: []
depends_on: []
metadata: {"baseline":"74029cde11a5d3368ad40843fde281e6502bcfea","reservation":"docs/issues/_reservations/ASK-0160--ASK-0160--e09af654caba.json","strategy":"direct","mandate_revision":2}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"565eb62d251a99b6f631a27afdd7453da42b0182","evidence":{"kind":"observation","detail":"Compared all 23 source entries to declared selections, named callers and bundles. The decision table covers one removal, ten rewrites and twelve updates."}},{"criterion":"AC2","outcome":"pass","revision":"565eb62d251a99b6f631a27afdd7453da42b0182","evidence":{"kind":"command","detail":"Counted whole files with o200k_base. All retained entries and eight representative reading sets shrank. Verified 183 local links."}},{"criterion":"AC3","outcome":"pass","revision":"565eb62d251a99b6f631a27afdd7453da42b0182","evidence":{"kind":"command","detail":"Portable source, privacy, documentation, public MASK examples, bundle, two-consumer imports and applicable helper tests passed. Windows-only checks skipped."}},{"criterion":"AC4","outcome":"pass","revision":"d11750c8199a893b341c69d2681cdafe6ab6cd90","evidence":{"kind":"command","detail":"skill_evals.py check found 88 routing, 22 decision and 44 work cases for the 22 catalog IDs. Seven scorer tests passed, including negative controls."}},{"criterion":"AC5","outcome":"pass","revision":"d11750c8199a893b341c69d2681cdafe6ab6cd90","evidence":{"kind":"command","detail":"Conditional import reference at 565eb62. Strategy preservation, instruction paths, adoption and renderer tests passed. Evaluator rejects an import guide read on live resume."}}]
---

# Review and streamline the canonical skill library

Review every catalog entry for value beyond ordinary model behavior. Decide
which to retire, rewrite or update, then make the changes in the source library.
Preserve consumer compatibility, evidence requirements, approval boundaries
and third-party notices. Live deployment and consumer changes are outside scope.

- AC1. Record a decision and rationale per skill, including any retirement impact.
- AC2. Reduce discovery and task reading. Measure against the baseline, check
  common paths and keep specialized procedures and helpers reachable.
- AC3. Verify package, workflow and catalog integrity, including disposable
  consumers and the public MASK command paths. Record limitations.

The owner requested evals for every retained skill and asked to keep live
import details off ordinary RFC execution paths.

- AC4. Provide behavioral and discovery evals for each current catalog ID.
  Check coverage and scoring, including failures, without deploying test data.
- AC5. Keep RFC intake conditional. Distinguish import-only from execution
  and verify the cost of resuming an adopted plan.

## Decisions

Retired one skill, rewrote ten and updated twelve. A rewrite changes the
procedure or its scope. An update keeps the procedure and trims its guidance.
The table counts tokens in each complete `SKILL.md`, including frontmatter.

| Skill | Decision | Before | After | Reason |
|---|---|---:|---:|---|
| `acquire-audio` | Update | 1,388 | 676 | Keep cue selection, rights, exact audio digests and listening gates. Load the LFS or platform checks only for that delivery. |
| `attended-review` | Rewrite | 1,551 | 862 | Separate preparation, presentation and intake. Route by recorded mode and reuse the tested question generator. |
| `author-rfc` | Update | 1,181 | 620 | Default to a compact draft. Reserve pack generation, amendments and interviews for requests that need them. |
| `bpr-cycle` | Update | 1,128 | 553 | Require a complete, consistent review round before acting. Keep reviewer grants, exact edits and response scope explicit. |
| `clang-split-refactor` | Rewrite | 2,259 | 746 | Organize the tools around planning, extraction and verification. Keep alternate builds and inlining checks. Remove destructive reset examples. |
| `coauthoring` | Rewrite | 1,063 | 351 | Fold the voice guide into the drafting steps. Keep thesis changes under author control and check what a reader can infer. |
| `code-simplifier` | Rewrite | 719 | 136 | Drop general coding advice. Keep the named cleanup request for existing callers, restricted to the requested diff and behavior checks. |
| `concept-art-approval-pipeline` | Rewrite | 2,237 | 826 | Start at the requested stage. Bind decisions to exact files and load character, platform and review procedures when needed. |
| `cpp-architecture-rules` | Update | 667 | 367 | Keep rule coverage, near-miss cases, hostile inputs and comparisons with prefilters disabled. Refer to the engine for rule details. |
| `disk-hygiene` | Rewrite | 1,835 | 608 | Split diagnosis, plan approval and monitoring. Preserve manual invocation, dirty-work safeguards and exact-hash approval. |
| `grill-me` | Update | 664 | 351 | Keep explicit answers, question dependencies and versioned confirmation in one reusable interview procedure. |
| `grill-rfc` | Update | 748 | 363 | Reuse the interviewer and authoring skills. Focus on counterexamples, acceptance gaps and propagating answers through the draft. |
| `implement-rfc` | Update | 673 | 482 | Separate status, usage and review from execution. Load intake only on import. Keep saved strategy fingerprints valid. |
| `instamat-image-to-pbr` | Remove | 918 | 0 | The owner found little use for the renderer. No observed selection, bundle dependency or active caller justified the wrapper. |
| `manage-agent-skills` | Update | 1,217 | 724 | Map requests to public MASK commands. Keep exact versus incremental selection, plan review, recovery and scope checks. |
| `pr-tour` | Update | 1,100 | 581 | Keep draft ownership, stop-by-stop review and explicit publication authority. Leave the command catalog in its reference. |
| `remote-station` | Update | 986 | 408 | Route status, launch, installation and diagnosis separately. Keep writer ownership and takeover safeguards upfront. |
| `sprite-sheet-animation-updater` | Update | 870 | 403 | Keep frame registration, motion and loop checks. Require an independent body check when the sample detector cannot apply. |
| `technical-humanizer` | Rewrite | 7,933 | 698 | Replace the style catalog with stance, evidence and meaning checks. Preserve technical terms and test changes to scope with short examples. |
| `trellis-image-to-3d` | Rewrite | 2,596 | 636 | Separate local image prep and GLB audits from hosted generation. Keep provider, cost, PBR and retry constraints. |
| `ux-design` | Rewrite | 2,208 | 713 | Select references by platform and interaction. Keep checks for real content, focus, layout changes and observable behavior. |
| `wizard` | Update | 517 | 311 | Keep resumable manual steps, secret handling and the boundary between measured observations and human answers. |
| `writing-for-agents` | Rewrite | 2,761 | 469 | Replace general prompt advice with tests for a consequential instruction, a nearby non-trigger and the cost of each path. |

### Retirement and compatibility

The local `mask list --all --json` inventory covered 38 available scopes and
44 cached scopes across two pages. Every retained ID had at least one live
declaration. This measures selection only. For instance, `code-simplifier`
has two live declarations and a named role in MASK examples. Its remaining
136 tokens give that request a narrow scope.

InstaMAT had no matching declaration in either group. Removed its catalog
entry, package, helper and README row. Neither bundle changed. Existing locks
and historical records remain intact. Earlier revisions still contain the
old package. No live installations changed.

### Size and behavior checks

Compared `74029cd` with `565eb62` using `tiktoken` and `o200k_base`. Summing
each entry once gives **37,219 → 11,884 tokens** (68% less). The descriptions
alone went from **1,311 → 473** (64% less). Each retained entry shrank.
Counting all entries, Markdown references and `SKILL-MECHANICS.md` once each
gives **145,168 → 113,810** (22% less), including the separate import guide.
These are static text counts. Actual reads, latency and task success depend
on the host, model and task.

| Representative reading set, whole files | Before | After |
|---|---:|---:|
| Skill editing with package mechanics | 3,595 | 770 |
| RFC interview with both companions and a compact template | 2,755 | 1,496 |
| Direct RFC work with strategy, engineering, board, plans and closeout | 6,123 | 5,217 |
| Web interface | 2,735 | 1,240 |
| Qt editor with desktop and editor guides | 5,093 | 3,598 |
| Art review with both skills, offline and private hosting guides, questions, waits and the full session contract | 20,451 | 15,283 |
| TRELLIS image preparation | 3,301 | 856 |
| Retained audio with rights and repository guides | 3,904 | 3,192 |

Traced boundaries where reading less could change the result. A draft stays
a draft after an interview. A status request skips execution preflight.
A review comment leaves acceptance pending. Local GLB inspection needs no
upload. A disk scan grants no authority to prune.

### Evaluations

[The evaluation guide](../../../evals/README.md) covers all 22 suites. Each
has two matches, two near misses, a decision with plausible alternatives and
two work samples with explicit assertions. Answer keys stay separate from
the prompt export. A missing suite or a duplicate result fails validation.
The 22 decisions have seven, eight and seven correct answers in positions
A, B and C. Choosing the longest answer gets seven right.

The [RFC suite](../../../evals/implement-rfc.json) pairs import-only with
resume from an adopted plan. The latter fails on a recorded read of
`references/import.md`. Keeping this a conditional reference also removes
intake instructions from lane setup. The direct reading set dropped from
5,288 to 5,217 tokens in this step alone. No new skill or bundle entry.

### Verification and limits

- Checked 183 local links, catalog membership and invocation metadata. MASK
  validated all 22 packages. The generic skill-creator checker still rejects
  the existing `compatibility` fields for `bpr-cycle` and `pr-tour` and
  `disable-model-invocation` for disk hygiene. Both fields are intentional.
- Ran the shipped Python modules in groups against local fixtures. Final
  results cover 1,009 passing tests and two native Windows skips on macOS.
  This includes 15 hosted-review checks against the local hub at `5b156df`.
  The Node review page checks also passed.
- With MASK at `e3c0c57`, the public examples, RFC bundle lifecycle and
  selected imports passed in temporary consumers. Early fetch timeouts and
  C++ timing failures under heavy load passed on rerun at the original limits.
- Seven additional scorer tests passed, including invalid results, wrong
  answers and a forbidden reference read. The review helper accepted a sample
  decision manifest without waivers. These checks establish coverage and
  scoring behavior. No independent model comparison or host-loading
  qualification was run.

Review was direct. No independent reviewer was used.
