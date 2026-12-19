# Acceptance walkthroughs

These test scripts are proposed for implementation. No runs are asserted. Names, versions and numbers below are illustrative fixture values. Capture the actual values during a run. A single test harness pretending to be two owners is insufficient for the first demonstration.

## Two worktrees

Use two independent clients A and B, separate worktrees and distinct worker sessions under the same account. Use one local private coordination endpoint, a synthetic project, a disposable Git origin, a reviewer and a fresh reader C. No archive or full preset is installed. Log the integration ref, file tree and initial counter high water. Keep private endpoints and raw evidence out of shared fixtures.

1. **Intake.** A submits a small portable source containing two related issues and one authored milestone. Drop the reply after the operation commits. B files a newly discovered issue with its own operation key and origin breadcrumb. A retries the same source. Verify that only three fresh issue IDs exist, the pack map is identical, the independently filed ID is disjoint and the original exit text is intact. Retry a logically identical repack with a new transport key. Change one source byte under the original key and expect a conflict. A malformed separate pack must leave every high-water value unchanged.
2. **Find the unmerged card.** B publishes the new body on the test topic ref with its commit, blob and stable path. A resolves it by ID and verifies the exact bytes before the branch merges. Compare an unavailable ref and a mismatched blob. Neither permits a claim. Both clients can use `rg` on their own checked-out files. Record the unchanged integration ref.
3. **Race.** Establish Ready under the fixture policy. Send simultaneous compare-and-set claims against that same version. Lose the winner's response. Recover it as below. Continue from the newly authorized worker. Disconnect one client, keep an ordinary local edit and attempt a new shared claim. Expect refusal. Reconnect and show that an old card revision cannot be finished.
4. **Review.** Present a proposed behavior change and one unresolved question as separate candidates. Send a private summary with the precise choice, impact, evidence and proposed action. Deliver it twice to test deduplication. Have a real reviewer decide one and hand back with the other pending. An unattended synthetic verdict cannot substitute for that observation. Drop the acknowledgement after the receiver writes. Restart and read the single matching result through the actual producer reader.
5. **Rediscover.** Hide both chats and withhold original item IDs. From C search for the change by topic. Open the reviewed bytes, original attribution, rejected or pending material, uncommitted identity where applicable and explicit absence of landing. Verify the evidence gates below. Test an unrelated account for access denial. Publish a corrected candidate and verify that the previous verdict remains attached to its original content.
6. **Report.** Compare main against the starting ref before any optional fixture merge. Show zero commits attributable to ID allocation or status moves, a stable card path, one winning claim, the exact handback and outstanding checks. A separate test merge may exercise the landing adapter on a disposable integration ref. Do not infer that the reviewed candidate landed unchanged if the merge altered it.

## Lost response and reassignment

| Event | Immutable operation result | Current state or permitted action |
|---|---|---|
| A and B request Ready version 8 | A succeeds at generation 4, B conflicts in this example | A holds version 9. Swap labels if B wins |
| A loses its reply and reads its key | The operation still says success at generation 4 | Confirm A still holds generation 4 before continuing |
| A stops and the coordinator reconciles local effects | Explicit reassignment with actor and reason | B holds generation 5, version 10 |
| A retries its original request after restart | The same success receipt survives | Current owner is B. A may inspect permitted history only |
| A sends a new finish, release or receipt attachment with generation 4 | Conflict, zero protected writes | B's binding and pending evidence are unchanged |
| B releases and A starts a new session | Prior IDs and receipts remain historical | A needs a fresh eligible claim. Same account alone grants none |

For every observation log the operation key, request identity, project, item, actor/session, authority epoch, expected version, base, card identity, result and time-stamped current state. Reusing a key with another payload must not mutate state. Test a crash before commit as well. A lookup with no committed result allows replay of the original key and intent, never a replacement key guessed from a timeout.

## Evidence gates

Fixtures use two explicit edges to the same prerequisite. The review edge requires acceptance of candidate X. The landing edge requires verified integration of matching content. A separate legacy edge keeps its Done rule. The cells describe only these edges. Other unmet checks still apply.

| Evidence currently verified | Accepted review of X | Landed X | Legacy Done |
|---|---|---|---|
| Measurement, branch commit or pending review | Held | Held | Held |
| Accepted handback for X, no integration | Open | Held | Held |
| Integration of X, human review pending | Held | Open | Held |
| Both verified for X, final test pending | Open | Open | Held |
| Completed acceptance and both receipts | Open | Open | Open |
| New requirement for Y while only X evidence exists | Held for Y | Held for Y | Existing completed X stays historical. File new work for Y |

Check a revoked verdict while the dependent is active. Preserve its local work, hold the affected completion and require reconciliation. Do not erase a real Git landing.

## Archive demonstration

Use a **different** disposable repository with a private LFS test remote, an outside-tree cache and two independent clients. No tracker, live Hub or worker service is needed.

1. Create a synthetic historical evidence file with a unique random phrase, an original path, review note and a stable versioned link. Record its bytes, hash and working-tree search hits. Generate the phrase outside tracked test instructions. Add a current rule, an unresolved handback, a stale backend claim and a scoped negative trial. Use the [reference cases](evidence/REFERENCE-CASES.md) as private test input or substitute synthetic names for distribution.
2. Preview scope, supersession and incoming links. Check proposed replacement wording. Block a dangling reference and a changed source. Demonstrate period and size rotation on separate boundaries. Keep unrelated permissions apart. Inspect the volume manifest and catalog. Record the actual codec, version, costs and repository diff.
3. Fetch through the second client, verify every member and restore to an empty directory. Reject a damaged payload, unsafe path, missing member and wrong digest. Advance a simulated grace clock while keeping originals. A missing grace policy must disable removal. Approve a separate removal diff only on the qualified fixture.
4. In a checkout skipping history payloads, run `rg -F -- "$HISTORICAL_PHRASE" .` and query default AgentDocs context. Require no historical phrase in either. A current control term must be found. Exact history lookup should identify the required volume and explicitly fetch it only on request. A missing authorized payload yields an incomplete result. Search again by workload with no ID and verify that stale advice remains historical.
5. Repack into a new volume while retaining the original. Resolve the old versioned link and original path alias to identical bytes. Restore the previous catalog, then restore the original path. Refuse to overwrite a new edit. Compare byte counts and hashes. Report normal checkout transfer, explicit search time, restore time and observed limits. Prior Git history remains intact.
