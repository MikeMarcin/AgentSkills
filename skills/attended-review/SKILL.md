---
name: attended-review
description: Prepare, run or resume human acceptance reviews with protected candidates, partial decisions, microphone sound examples and hosted, Tailscale or offline handback.
---

# Attended review

Use only for work needing human judgment. The calling workflow owns selection,
acceptance and Git. Use Python 3.11+ with the installed helper:

```sh
python3 scripts/attended_review.py --repo-root ABSOLUTE_CHECKOUT status
```

Keep the same checkout, state and registry throughout. For personal workflows,
pass `--repo-root SOURCE --state RUNTIME/attended-review` (outside `SOURCE`)
and a consistent `--registry` on every command. On resume, read `status` for
the recorded mode and reconcile events first.

## Prepare a new review

1. Inspect `project-config` for this checkout's route. Select its human waits.
   Couple choices only when they require one verdict. Keep repositories separate.
2. Read [question authoring](references/question-authoring.md) before writing
   a version 3 manifest, and [session contract](references/session-contract.md)
   for preparation, protection and CLI shapes. Choose `build`, `design`,
   `decision` or `audio`. Group competing sounds
   [by cue](references/question-authoring.md#cue-auditions). For audio clips or
   recorded microphone examples (`init --legacy`), read
   [audio and sound examples](references/audio-questions.md). Bind each exact
   revision, path and resource; keep identifiers/paths out of question prose
   and secrets out of content and logs. Use reviewed argument arrays or project
   adapters for preparation.
3. Run `check --manifest FILE`. Fix violations or justify permitted waivers
   visibly. Run `init --manifest FILE` (add `--legacy` for requested local or
   pass-through mode), then `prepare` (`--include-slow` / `--max-items` as
   needed). A v3 `build` requires a launch check; use `ready ID --evidence TEXT`
   only after performing the relevant check.

## Present in the recorded mode

- **Hosted** — Follow [hosted review](references/hosted-review.md). Verify
  the project route. Explicitly select ready candidates for `hosted-publish`
  and share only authorized, supported media or links. Present the collaboration
  URL. Receive the authorized reviewer's frozen Hand Back with `hosted-poll`
  from the original session directory. Retry there after interruption, check at
  work boundaries and give a manual resume path when waiting only on reviewers.
- **Legacy** — Before sharing, read [driver waiting](references/driver-wait.md)
  and [Tailscale Serve](references/tailscale-serve.md). Start `serve --tailscale`
  by default, even locally. Keep the host running and promptly give the full
  private HTTPS capability URL. Respect setup permissions. When configured,
  the host tries to list on the [pass-through hub](references/hub-publication.md)
  unless you pass `--no-hub`. Use loopback or offline by choice or explicit
  fallback. **Start with what's ready** cancels remaining preparation in this
  batch while preserving ready items. Continue independent work; when only
  human input remains, use the qualified wait or manual fallback.
- **Offline legacy and recovery** — Read
  [offline intake and recovery](references/offline-and-recovery.md). After
  preparation use `html --output FILE` and `import --file FILE` for partial
  exported JSON. Browser storage alone never records durable intake. Match the
  helper to the session version.

## Reconcile and protect

At task boundaries, after waiting and on resume, verify the session ID and
read `status --after SEQUENCE` from the consumed cursor. Process existing
handback immediately. Persist the cursor **after** reconciliation and before
further dispatch. Apply explicit verdicts only to their exact candidates.
Keep comments, skips, pauses and timeouts separate from answers. Allow partial
progress. Use `observe` for measured evidence and `wizard` for manual steps.

Before potentially invalidating work, check `conflicts --paths ... --resources ...`.
Only on explicit resume of development, release affected candidates with
`resume-development`, then reprepare affected pending items while preserving
prior verdicts on their original versions. Legacy `stop` ends only this
checkout's host, leaving protection intact; resume with `serve`.
