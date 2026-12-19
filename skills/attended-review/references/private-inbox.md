# Private local inbox

Use this optional offline adapter for a single local review under one trusted
OS account. Keep a separate owner-only directory for each origin, reviewer and
project. OS isolation controls access. Labels verify routing and cannot
authenticate a second person sharing the account. Never point a hosted review
at this writer. No network, tracker, auto-send or permission change is involved.

Prepare a dedicated legacy SQLite session with the ordinary v3 manifest checks,
external state and private registry. Use only material approved for this
audience. The whole session, including history, will be returned to the origin.
For each decision put the exact UTF-8 artifact in `document`, explain delay
in `why`, and the recommendation and alternative in `note`. Set metadata
`state` to `working` or `committed`, `base` to the full verified Git commit
and `material_sha256` to the document digest. Include that digest and base
in the revision. Protect the relevant paths. Recheck changed inputs before
intake. Release and replace only affected candidates using the producer.

Put the same private `route.json` in the existing state, inbox and origin
directories. Set string fields `project`, `review`, `recipient`, `origin` and
`session` (the actual producer session ID). Keep routes fixed across retries.
Use `python3 scripts/review_inbox.py ACTION --project PROJECT --recipient USER`
with these arguments per action.

- `notify --state STATE --repo-root ROOT --registry REG --box INBOX --candidate ID`
  writes a bounded request. A missing .sent file means retry the same call.
  Give the recipient the request and the producer's offline HTML. Import only
  their explicit exported answers against this same session.
- After explicit Hand Back, `freeze --state STATE --repo-root ROOT --registry REG`
  binds the current export. Preserve the original even if delivery fails.
- `deliver --state STATE --box ORIGIN --sequence NUMBER` verifies both ends.
  Retry an unacknowledged snapshot before freezing a later correction. Keep
  divergent histories separate for reconciliation.
- `search --box ORIGIN --query TEXT` reads verified records directly. A missing
  or damaged archive is an error. Inspect the latest snapshot and its pending
  items before attaching evidence. A verdict says nothing about integration.
