---
name: attended-review
description: Prepare, run or resume human acceptance reviews with protected candidates, partial decisions and hosted or offline handback.
---

# Attended review

Use only for work needing human judgment. The calling workflow owns selection,
acceptance and Git. Use Python 3.11+ with the installed helper, for example

```sh
python3 scripts/attended_review.py --repo-root ABSOLUTE_CHECKOUT status
```

Keep the same checkout, state and registry throughout. For personal workflows
use [external state](references/session-contract.md#external-runtime-state).
On resume, read `status` for the recorded mode and reconcile events first.

## Prepare a new review

1. Inspect `project-config` for this checkout's route. Select its human waits.
   Couple choices only when they require one verdict. Keep repositories separate.
2. Read [question authoring](references/question-authoring.md) before writing
   a version 3 manifest. Use the [manifest fields](references/session-contract.md#manifest)
   for preparation and protection. Choose build, design, decision or audio.
   Group competing sounds [by cue](references/question-authoring.md#cue-auditions).
   For recorded sound feedback use `init --legacy` and
   [sound examples](references/session-contract.md#sound-examples).
   For auditions follow the [audio guidance](references/session-contract.md#audio-questions-manifest-version-2).
   Bind each exact revision, path and resource. Keep identifiers
   and paths out of question prose and secrets out of content and logs.
   Use reviewed argument arrays or project adapters for preparation.
3. Run `check --manifest FILE`. Fix violations or justify permitted waivers
   visibly. Run `init --manifest FILE` (add `--legacy` for requested local or
   pass-through mode), then `prepare`. Use `--include-slow` and `--max-items`
   as needed. A build requires a launch check. Use `ready ID --evidence TEXT`
   only after performing the relevant check.

## Present in the recorded mode

- **Hosted** — Follow [hosted review](references/hosted-review.md). Verify
  the project route. Explicitly select ready candidates for `hosted-publish`
  and share only authorized, supported media or links. Present the collaboration
  URL. Receive the authorized reviewer's frozen Hand Back with `hosted-poll` from the
  original session directory. Retry there after interruption. Check at work
  boundaries and provide a manual resume path when waiting only on reviewers.
- **Legacy** — Before sharing, follow [driver waiting](references/driver-wait.md)
  and [Tailscale Serve](references/tailscale-serve.md). Start `serve --tailscale`
  by default, even locally. Keep the host running and promptly provide the full
  private HTTPS capability URL. Respect setup permissions. When configured,
  the host tries to list the session on the [machine hub](references/session-contract.md#machine-default)
  unless you specify `--no-hub`. Use loopback or offline by choice or as an
  explicit fallback. **Start with what’s ready** cancels remaining preparation
  in this batch and preserves ready items. Continue independent work. When only
  human input remains, use the qualified wait or its manual fallback.
- **Offline legacy** — After preparation use `html --output FILE` and
  `import --file FILE` for partial exported JSON. Browser storage alone cannot
  record durable intake. Match the helper to the session version.

## Reconcile and protect

At task boundaries, after waiting and on resume, verify the session ID and
read `status --after SEQUENCE` from the consumed cursor. Process existing
handback immediately. Persist the cursor **after** reconciliation and before
further dispatch. Apply explicit verdicts only to their exact candidates.
Keep comments, skips, pauses and timeouts separate from answers. Allow partial
progress. Use `observe` for measured evidence and `wizard` for manual steps.

Before potentially invalidating work, check `conflicts --paths ... --resources ...`.
Only on explicit resume of development, release affected candidates with
`resume-development`. Reprepare affected pending items. Preserve prior verdicts
on their original versions. Legacy `stop` ends only this checkout's host,
leaving protection intact. Resume with `serve`.
