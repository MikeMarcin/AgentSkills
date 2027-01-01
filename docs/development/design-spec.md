# Maintaining design-spec

The [conversation](../../skills/design-spec/SKILL.md) and the
[author's grounding step](../../skills/author-rfc/SKILL.md#ground-and-decide)
have different jobs. Explore the choice in chat. At drafting time, check
which parts can actually enter the contract. A direct author skips the
conversation. [Capability discovery](../../skills/agent-docs/SKILL.md#find-an-existing-capability)
owns search, and [implementation verification](../../skills/spec-toolkit-core/references/verification-and-closeout.md#verify-the-behavior)
owns proof against the delivered path.

When local rules could change a choice, use the same consumer path and task
in design and drafting. For example, on a project that uses `design`, look up
`context path/to/caller --task design` in both. Check project guidance or
source for gaps, including when the context budget is exceeded. The
[AgentDocs instructions](../../skills/agent-docs/SKILL.md#find-applicable-guidance)
cover invocation and how to read the result.

## Revisit one decision

The owner's unfinished *Architecture Is the Optimization* informed these
choices (manuscript revision `0868599416`). Chapter numbers
are locators for maintainers. The [cases](../../evals/design-spec.json)
and [museum conversation](../../evals/design-spec/README.md) work without
the book. Use the table from either end. If a chapter changes, try the
corresponding case and its exception. If a trial fails, locate the first
wrong inference, keep the smallest example and check whether the book,
skill or grading rule needs a correction. Record the counterexample with
the case before adding an instruction.

| Manuscript topic | Decision in the skill and its limit | Trial that could change the advice |
|---|---|---|
| I.1–3, I.6, cost and reuse | At the first mismatch, give an input, what the existing owner could supply and what stays local. | [Case 8](../../evals/design-spec.json) and [direct authoring case 5](../../evals/author-spec.json). Compare a printable rectangle from measured edges with a local crop. Case 4 keeps the distinct identities of packet codes and listings local. |
| I.14, IV.1, the assembled path | Follow another observer through the join. A claim confined to one component can stop there. | Museum, cases 2–3. Card order looks correct while lookup exposes another room. Try reopening with only the off-list room changed. |
| I.7–11, II.11–12, III.5, identity and visibility | Consider replacement, who can commit or retry, and a late failure. Independent updates and progress can be visible early. | Cases 2 and 5. Reuse a stop number or fail the last row. A live preview and settlement reader have different obligations. |
| I.12–13, IV.2–4 and IV.8, counterexamples and measurement | Choose a result that can change the decision. Confirm the relevant input reached the right reader. A real empty answer can be correct. | Case 6. Today's scanner misses all archived receipts. Compare known codes at the archive. If cost is disputed, compare work per scan and per refresh at actual volumes. |
| I.15, IV.11–14, authority and changes | Preserve the reason, source and deciding test when shortening. Reopen dependent options without revisiting unrelated decisions. Skip ceremony for routine edits. | Cases 1, 3, 5, 7 and [direct authoring case 4](../../evals/author-spec.json). A changed deadline puts the sweep back in contention. Compare what the recipient would build with what the user chose. |

## Trial observations

Astra 6.3 and Opus 5.6, both at xhigh, worked in the same two sessions throughout.
These were formative trials, with different prompts and prior knowledge.
They do not measure automatic routing or an improvement over ordinary chat.

- Without the skill, the pickup conversation found the archive and the
  repeated-stop ambiguity. The short note relocated a calculation from
  dispatch to storage and silently picked a strict time boundary.
- An early installed draft found the second museum view and dropped
  filtering when the user changed the goal. The proposed diff kept storage
  open. The note widened “other titles” to “any title” and lost an assumption.
  The author also ran project code to test the first suggestion. We tightened
  scope preservation and separated reading from executing project code.
- In the next trial the agent kept plant codes distinct from listing slugs,
  proposed reusing exact lookup for returns and stopped after a short caption
  recommendation. A separate short import note yielded a proposed diff with
  live progress, isolated settlement and no requirement for a second table.
- Standalone at `309eaa1`, only the requested exploratory file changed.
  The author found the untracked proposal but proposed checking an archive
  via a scanner that never calls it. The missing authoring skill left the
  handoff in chat. After discussion we changed the experiment rule and
  case 6. At `8b1a621` the upgraded skill proposed testing the same local
  book ID in two branches through the resolver, avoiding a paid dispatch.
  That checks identity. Searching by title remains a separate question.

Standalone design requires one skill file. A standing draft requires
`author-spec` and `author-rfc` without loading RFC materials. Use
`skill_md_bytes` from `scripts/skill_evals.py stats --skill ID` to compare sizes.
The three museum turns took about 17, 13 and 39 seconds including critique
in the last turn.
The final resolver turn took about 19 seconds. These are run durations.
Provider token counts were unavailable. For a comparison use
[separate fresh trials](../../evals/README.md#run-a-comparison) and include
tool reads and failed decisions in the cost.

With MASK at `46840e9`, [the disposable toolkit check](../../skills/spec-toolkit-core/tests/verify_toolkit.py)
upgraded `c0bc48c` to `8b1a621` using `--rfc-revision c0bc48c --upgrade-toolkit`.
It also verified standalone selection, adding both authors, bundle removal
and preservation of the consumer's active work. The [authoring package
test](../../skills/author-rfc/tests/test_portable_handoff.py) initially failed
when a local clone raced Git's background repack. It passed after switching
that fixture to Git's transfer protocol.

## Feedback for the manuscript

- **I.6** Separate conditions for sharing from reasons it might pay. Try
  showing the common operation inside a workflow with an unwanted effect.
  A counter needs the archive lookup but must never send another receipt.
- **I.7 and I.14** Follow a single example to two readers. Show why import
  progress can advance while settlement waits, and when a result can be
  reconstructed later from accepted state.
- **I.13 and IV.2–4** Include a plausible experiment that always fails
  upstream. Two valid receipts differing only in case catch both an
  unreachable lookup and a test that accepts any match.
- **I.15 and IV.12–14** Carry a rejected alternative through a changed
  premise and a short handoff. Preserve what was proposed, where, and
  which objection disappeared. A later draft can guide today's extraction
  without explaining yesterday's choice.
