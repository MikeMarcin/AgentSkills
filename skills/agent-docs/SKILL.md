---
name: agent-docs
description: Find reuse or extension options for a design, draft or workaround before choosing a new mechanism, even without a known path. Browse standing specs, find task instructions, validate or scaffold guidance and propose corrections.
---

# AgentDocs

Use Python 3.11+. Set `SKILL_DIR` to this installed skill and `ROOT` to the
consumer checkout. `scripts/agent_docs.py` also runs alone with the standard library.
Context lookup and validation need no scaffold or installation changes.

## Find an existing capability

When a design or draft could introduce a new mechanism, start with one lookup.
Skip routine edits on a known path. Translate the user’s example into
what the system does. Include a single technical keyword alongside the
example since longer phrases must match literally. For a workaround,
search for the underlying operation.

```sh
python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" discover "double charge" idempotency "duplicate request"
```

`discover` uses Git to search tracked AGENTS.md, README.md and Markdown under
`docs/`. It also works on a plain source snapshot. Use `--rev COMMIT` for
history. It needs no registry. With one, it also searches registered current
Markdown contracts.

Give one to five literal alternatives. Matches ignore case and can
occur inside words. A term with no hits leaves the others in play.
If one eligible file matches more distinct terms than any other,
it comes first even when more than 96 files match.

At most 96 files reach scoring, including a match for each term
that has one. Path and heading matches take priority over
registration when term counts tie. You get up to five excerpts.
`registered_contract` identifies a registration. Use `specs --show` to check
the actual contract. Explicitly noncurrent sources stay out of discovery.
If results are truncated or empty, narrow a broad term or check the
project index and source. An empty search does not
rule out a capability.

Check the strongest lead against one real caller or test at that revision.
If the full workflow does not fit, could its owner expose the smaller operation?
Name the actual constraint and the smallest change that could remove it.
Keep any unresolved comparison, source path and deciding test in the draft
itself or the existing handoff. Keep a local solution when the evidence fits it.
Search results alone establish neither current behavior nor a duty to share.

## Browse standing specs

Start with `specs` when the user asks for standing contracts. No target path
or task is required. Return a short list with titles, paths and scope.

```sh
python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" specs
python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" specs --search "retry"
python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" specs --show docs/retry.md --rev main
```

Search matches literal text in paths and bodies. Open an exact listed path
to see its Markdown and local links. Keep the selected revision across calls.
Use `--path lib/client.py` and `--task test` to narrow registrations.
For governing instructions and task sections, use **Find applicable guidance**.

The default lists current contracts in `.agent-docs.json`, including those
with `context: false` reserved for browsing. It also lists `ahead` contracts,
which are accepted but not in effect yet. `context` leaves those out, so it
returns the rule that applies today. Add `--all` for history and unclassified candidates. If the registry is absent or empty,
say so. Follow the project's own index if available. A filename or linked
proposal alone cannot establish current behavior. Report unresolved matches
and stale evidence. Browsing leaves the checkout unchanged.

## Find applicable guidance

Choose the consumer-relative path and task. For example, to work on parser tests

```sh
python3 "$SKILL_DIR/scripts/agent_docs.py" --root "$ROOT" context lib/parser.py --task test
```

Add `--rev COMMIT` for a Git tree. Use `validate` with the same arguments
for a focused check. Exit 2 means unresolved context. Inspect the reported
issues and sources in order. Resolve conflicts with both sources before acting.

If you expect another lookup in this checkout, add `--record-seen FILE` with
a new path in a temporary directory outside the checkout. When you still have
that guidance in context, add `--seen FILE` to the next lookup. It checks all
applicable guidance and returns `reused` references with source paths and start
lines for unchanged sections you already have. New and changed guidance uses
the normal text budget. To carry the receipt forward, use both flags with
different files. A missing or invalid receipt falls back to the normal lookup.
Omit `--seen` if earlier text is unavailable or you need to read it again.

If the budget runs out, repeat the same lookup with both flags to get the next
sections. When no new text fits, open the reported source directly. Resolve the
other reported issues before acting.

The root and applicable ancestor AGENTS.md files apply automatically.
Use `## Task: test` for a task-specific section ending at the next second-level
heading. A line such as `Rule output = json` declares a constraint that can be
checked for disagreement. Compare other prose yourself. Plain inline local
Markdown links to files and directories, simple heading fragments and line
anchors are checked outside code examples. Commands
and external links are never run. A changed digest calls for review.

## Set up guidance

For instruction edits, read the effective parent chain and the project's
own authoring rules first. Keep only boundaries, hazards and focused checks
that change a decision. Check the source, build and tests. Run any project
adapter checks as well as the relevant portable checks.

To preview a scaffold or register a source in `.agent-docs.json`, follow
[setup](references/setup.md). Preview first. Only `scaffold --apply` writes
the initial files. Preserve existing instructions.

## Review a standing contract

Describe effective behavior in ordinary Markdown registered as a current
contract. Compare `git diff TARGET...HEAD -- CODE TESTS SPEC ADR` and any
working changes. Review the old and new wording using the same path and task
with `--rev TARGET` and `--rev HEAD`. The branch proposes behavior for the
target until integrated. Keep the rationale and rejected choices in a linked
ADR. Leave the original RFC at its historical revision. If behavior is
unchanged, record why the refactor needs no contract change in the review.

## Curate evidence

For a proposed correction based on earlier evidence, follow
[Curator](references/curator.md). Keep the guide unchanged until the exact
proposal is reviewed and editing is authorized.

For explicitly requested synthetic history qualification only, follow the
[Curator history rehearsal](history.md). Keep local evidence loose until
independent verification, grace and a separate review.
