---
name: attended-review
description: Prepare or resume human acceptance reviews, collect feedback and microphone examples, and reconcile partial or offline handbacks.
---

# Attended review

The caller owns candidate selection, acceptance and Git. Run the installed
`scripts/attended_review.py` with Python 3.11+ and `--repo-root ABSOLUTE_CHECKOUT`.
Keep checkout, state and registry fixed. For personal workflows also pass
`--state RUNTIME/attended-review` outside the source and the same `--registry`
on every command.

## Choose the operation

- **Resume** — Check `status` for the saved mode and session. Follow
  [the session contract](references/session-contract.md#commands-and-driver-contract)
  and reconcile existing events before preparing or sharing anything else.
- **Offline packet or lost delivery receipt** — For a private local inbox,
  follow [inbox delivery](references/private-inbox.md). Retry the frozen
  snapshot before sending a correction. Ordinary browser exports use
  [offline intake](references/offline-and-recovery.md).
- **Draft or check a question** — Read [question authoring](references/question-authoring.md)
  for version 3. Run `check --manifest FILE`. Fix violations or justify allowed
  waivers visibly. Stop here for a draft or check alone.

## Prepare a new review

Inspect `project-config` for the route and read the
[session contract](references/session-contract.md). Keep repositories
separate. Combine choices only when they need one verdict.

Write and check the manifest as above. Choose `build`, `design`, `decision`
or `audio`. Bind exact revisions, paths and resources. Keep identifiers and
paths out of question prose and secrets out of content and logs. Use reviewed
argument arrays or project adapters for preparation. Show A/B captures of one
view with [`compare`](references/question-authoring.md#compare-pictures-of-one-view). For clips or microphone
feedback read [audio and sound examples](references/audio-questions.md).
Group competing sounds [by cue](references/question-authoring.md#cue-auditions).
Microphone feedback requires a legacy page.

Run `init --manifest FILE` (add `--legacy` for local or pass-through mode),
then `prepare` with `--include-slow` or `--max-items` as needed. A v3 `build`
requires a launch check. Use `ready ID --evidence TEXT` only after the check.

## Present in the recorded mode

- **Hosted** — Verify the route and follow [hosted review](references/hosted-review.md).
  Use `hosted-publish` only for selected, authorized ready material. Give the
  collaboration URL. On [Hand Back](references/hosted-review.md#receive-hand-back),
  run or retry `hosted-poll` from the original session directory.
- **Legacy** — Read [driver waiting](references/driver-wait.md) and
  [Tailscale Serve](references/tailscale-serve.md) before sharing. Default
  to `serve --tailscale` unless loopback or offline was selected. Respect setup
  permissions. A configured [hub](references/hub-publication.md) receives
  the private URL unless you pass `--no-hub`. Keep the host running and give
  the intended reviewer the full private URL promptly. **Start with what's
  ready** cancels remaining preparation in this batch.
- **Offline legacy** — Use [offline intake](references/offline-and-recovery.md)
  for `html --output FILE` and `import --file FILE`. Browser storage alone
  cannot establish intake. Match the session version.

Continue independent work. When only human input remains, use a qualified
legacy wait or give a manual resume path.

## Reconcile and protect

On resume, after a wait and at task boundaries, verify the session ID.
Read `status --after SEQUENCE` from the consumed cursor. Reconcile Hand Back
immediately. Save the cursor **after** reconciliation and before dispatch.
Apply explicit verdicts only to exact candidates. Keep unanswered items
pending. Comments, skips, pauses and timeouts grant no approval. Use
`observe` for measured evidence. If a manual step requires the separate
`wizard` skill and it is unavailable, report the pending step.

Before invalidating work, check `conflicts --paths ... --resources ...`.
Only on explicit resume of development, release affected candidates with
`resume-development`. Reprepare affected pending items. Preserve prior verdicts
on their original versions. Legacy `stop` ends only this checkout's host and
leaves protection intact. Resume with `serve`.
