# Local two-worker observation

On 2026-12-19 two processes under one local account used separate Git
worktrees and worker sockets. Reader C and the coordinator used separate
sessions. The disposable repo started with an empty tree at
`983fee39ebfbc53e329d3a58906ed247d53d4952`. The initial next issue and RFC
numbers were both 1. No preset, archive service, shared host or real tracker
was involved. Raw journals, routing data and human feedback remain private.

1. A lost the response to `pack`. B's `file` took APP-0003. A's replay and
   B's `repack` resolved the same first two IDs and the authored group
   `one` with exit “Follow the link”. Next issue was 4. Missing refs failed.
   Both readers resolved `issues/APP-0003.md` at topic commit
   `065b92589f06dc943342e977788aa285eaf424b8`.
2. In `race` one claim succeeded. A recovered generation 1 by lookup.
   Following inspection, `take` assigned B generation 2. A's replay still
   returned A's success alongside B's current ownership. Four stale writes
   (release, submit, attach and finish) failed. Disconnect denied `down`.
   Offline ownership was unknown. The service restarted with the same store.
3. `bind-review` and `bind-landing` bound different conditions to the same
   prerequisite. Two sends produced one local request. The person accepted
   the original recovery text and handed back with the separate timestamp
   decision pending. The accepted working file SHA-256 was
   `94eb9ee2fb8e6b49e063c4bc952fcb121d3b93d5f4249d1961e25a4048c1ba51`.
   The producer advanced from sequence 7 to 10. Its native archive SHA-256 was
   `8f4f127878595845a73a6e0efcee72b7b2a7bc780ce25a5d4b036540dc705bf8`.
4. After destination write, acknowledgement was deliberately interrupted.
   A new process retried twice. One verified snapshot survived. Topic search
   for “Ownership unknown” recovered the accepted working text and human
   attribution. Reading the entire snapshot also returned the pending
   question. Another recipient was refused. No landing was recorded.
   After `handback`, reader C saw only the review edge open. A's
   `human-ok` claim succeeded. B's `human-unlanded` failed on prerequisites.
5. Fixture main was unchanged, with zero bookkeeping commits. A was clean.
   B retained the two uncommitted review files. The service stopped.
   No remote access, production operation or deployment was authorized.

The [inbox tests](../../../../skills/attended-review/tests/test_review_inbox.py)
separately published a corrected candidate, checked that the original
verdict stayed with its original bytes and refused conflicting delivery.
The [coordination tests](../../../../skills/spec-toolkit-core/tests/test_shared_board.py)
cover changed source, rejected intake, offline edits and stale bindings.
The [evidence exercise](../../../../skills/spec-toolkit-core/tests/test_evidence.py)
uses synthetic withdrawal and landing. Those controls never change the
person's session or decide the timestamp question.
