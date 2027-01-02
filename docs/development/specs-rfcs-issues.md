# Specs, RFCs and issues: notes on the spec

Outside the contract, which is [specs-rfcs-issues.md](../specs/specs-rfcs-issues.md).

- **Accepted:** by the owner on 2026-12-31, as written. That text has SHA-256
  `55c6ed6be2e13a332d784439cac3d1c02c8b1fffd22fb5b9eba9b937745ecdf4`.
- **Changed:** on 2027-01-01 the owner accepted [one shared skill](#one-shared-skill-2027-01-01). The text with that change has SHA-256
  `ec2973f5c13e3e16434901e11cc70de308d6f34ae2b061c2fd319185d76ccc52`.
- **Changed again:** on 2027-01-01 the owner asked for [one package and one start](#one-package-and-one-start-2027-01-01). Claude wrote that text from the owner's
  words, and **the owner hasn't reviewed the wording yet**. It has SHA-256 `54b94f69904d692594d2f50f32294ade2fa3a4afaf391032232ecba8a8ea6759`.
- **In effect since:** 2026-12-31, with `1027295` and the filing text after it. Until then the page had a notice that it was ahead of the code. See [How it was checked](#how-it-was-checked-2026-12-31).
- **Written against:** AgentSkills `c847b47`.
- **Written by:** Claude, with GPT-6.3 Astra (xhigh) as design partner and reviewer.

## One package and one start (2027-01-01)

The first version of this spec made each command stop at its own level. `author-spec` came back with a diff and a list of things to do next, and
`implement-spec` was told not to use `implement-rfc`. So the owner had to carry the work from one command to the next. That happened in a real project: a
session wrote an accepted spec with 25 checks, no RFCs, and a menu of next steps.

**The owner's words:**

- "When I go to /design-spec then /author-spec I expect and entire spec with rfcs packaged and read to /implement-spec and I expect to be able to say
  /implement-spec on the whole spec or gif it individual rfcs or issues and for it to figure out how to properly delegate that work out."
- "Using the other implement skills as tools"
- "it is clear that it's a hierarchy and spec -> rfc -> isssues"

The first design of the toolkit, from 2026-12-19, already said this: spec, then RFC, then issue, and a large feature as one pack with its milestones. The first version
of this page lost it.

| Dropped | Now |
| --- | --- |
| "None of them requires another" | Going down, no level is skipped. Work can still start at any level and never needs one above it |
| An RFC is only for a choice with real alternatives | An RFC is one change that can be delivered and judged by itself. A small one is short |
| `author-spec` stops at the proposed diff | It stops at a complete package. The diff alone is there for whoever asks for it |
| `implement-spec` needs no RFC and creates issues only if the project wants them | It writes the RFCs and issues that are missing, and builds all of them |
| No command sends its reader to another command | Each uses the one below it, by skill name. Pointing at a file in its folder is still an error |
| The text has to be accepted first, in a step of its own | Starting `implement-spec` on a package accepts what is saved in it |

**Choices Claude made:**

- With several RFCs each goes to a fresh helper, and the session that hands them out builds nothing itself. That keeps its context small, and a modest model can do it
  because the judgment is already in the package. `--strategy direct` keeps all of it in one session. One RFC alone is always built in the session.
- A package is checked by a script, `spec_package.py`, because a person won't notice a check that no issue delivers.
- Open comparisons and existing code to reuse are written in the RFC and the issue, not only in the README. In an earlier project a comparison was lost between a
  review and its card, and finished parts were never connected to the product.

| Check | What was seen |
| --- | --- |
| SRI-1 | Two commands and nothing else typed. One page, one RFC, one issue, no plan. The notice came with the import and left with the code |
| SRI-2 | As before, in two sessions each |
| SRI-14 | As before. The saved strategy, the claim and the waiting result carried on after the upgrade |
| SRI-15 | A complete package, a diff, an RFC with two options and no issues, and an issue. Without `spec-toolkit-core` each of the six commands named it and changed nothing |
| SRI-17 | Three RFCs, four issues and a plan, with no questions. The function that already formats weights is named in the RFC and the issue that need it |
| SRI-18 | One start, three helpers, three RFCs built. The session tried every check again itself. The alert that only a person can see stayed open, with the command to run and what to look for. In another project the first part waited for a number that nobody had yet. It and the part that needs it stayed proposed, and the independent third part was built and closed |
| SRI-19 | The second RFC alone, and one issue alone. In both cases the rest stayed proposed. Two loose issues were finished and a third was left alone. An RFC that needs unfinished work named it, stopped and changed nothing |
| SRI-20 | Two accepted pages without RFCs. One start wrote two RFCs with their issues, built and closed them |

These were 40 new sessions (Claude Sonnet 5.6, with helpers on Opus 5.6) in throwaway projects. The whole set cost about 10 dollars at list prices, and the largest build about 2.

**Changed because of a trial:** a package that was brought in kept its old start command, which named a folder that was gone. Now its README links to the import record.

**Not shown by this:** independent RFCs built at the same time in worktrees (the sessions chose one after another), going on with a waiting part once its answer arrives, large projects, other models and hosts. The changed evaluation cases haven't been run blind.

## One shared skill (2027-01-01)

`implement-issue` and `implement-spec` only worked with `implement-rfc` installed, because it held the scripts. Now `spec-toolkit-core` is a
skill that all six commands load, the way Matt Pocock's `grill-me` uses his `grilling` skill.

**The owner's words:** "switch all the projects, i dont care about old script paths, force everything to migrate now". The proposal offered to keep
the old script paths working, and the accepted text is its version without them.

**Dropped promises, and what to do instead:**

- *A drafting command works when installed alone,* and so does `implement-rfc`. Install the `agentskills/spec-toolkit` bundle.
- *Packaged copies are generated and checked.* There are none left. The check now looks for new ones.
- *The `agentskills/rfc` bundle.* See [how to switch](../../skills/spec-toolkit-core/references/toolkit.md#switch-from-the-retired-rfc-bundle).

**Kept:** the settings folder `.mask/skill-config/implement-rfc/`, schema names, and the exact text of the recipes and the engineering contract. Saved runs are tied to it.

| Check | What was seen |
| --- | --- |
| SRI-2 | The issue, the spec change and the migration each stopped at their own end, in two sessions each. All of them found the shared skill by its name |
| SRI-14 | The toolkit from `c847b47` was upgraded with MASK while an issue was claimed under `coordinator-implementer`. The strategy, the claim and the waiting review carried on, and the RFC closed on its own criterion |
| SRI-15 | Three complete drafts and no live edits. Filing named the missing board and left the draft as it was. Without `spec-toolkit-core` each of the six commands named it, gave the install command and changed nothing |
| SRI-16 | The check finds a copied guide, a copied script, a changed copy under the same name, and a page that points into another command |

These were 21 new sessions (Claude Sonnet 5.6) in throwaway projects. `verify_toolkit.py` also upgraded projects from `832a434` and `c847b47`, and switched
projects from the retired bundle. It found that the old bundle has to go first: the older `implement-rfc` and the new skill set up the same helper roles, and MASK refuses both together.

**Not shown by this:** other models and hosts. Skills that need other skills are still not known to MASK. The bundle covers that for now.

## What changed (2026-12-31)

| Before | With this spec |
| --- | --- |
| `implement-spec` and `implement-issue` send the agent to `implement-rfc`, whose text for specs is 53 words | Each has its own steps and stopping point, and shared steps are read directly |
| `author-spec` sends the agent to `author-rfc`, which sends the result back | `author-spec` has its own steps |
| Shared procedures live in `skills/implement-rfc/references/`. Only scripts and schemas are in `spec-toolkit-core` | Shared rules have one source in `spec-toolkit-core`, and the sync script covers them too |
| `draft.py` has no way to name a spec, and `file_issue.py` refuses a card that does | Both carry the link |
| An ordinary plan binding doesn't notice a changed spec. Only the `threaded` recipe checks for that | Every way of working shows the change |
| No closing step mentioned the spec | An RFC that changed a promise waits for it |
| `agent-docs` has no status for an accepted promise that is ahead of the code | It can list one without a warning |

**Dropped:** forwarding as the way the spec and issue commands work. Existing calls give the same results, so callers
change nothing. The tests and evaluations that required the detour now check the outcome, and the evaluations forbid it.

**Not changed:** the card and plan formats, schema names and `.mask/skill-config/implement-rfc/`. The scripts stayed in the `implement-rfc` package at first. They
moved the next day.

## Decided by the owner (2026-12-31)

1. **An accepted spec may be ahead of the code,** with a notice on the page. The section "Ahead of the code" and SRI-6 stay.
2. **New work runs in the current session by default.** This replaces the default from ASK-0088 and ASK-0089, for issues, specs and RFCs alike. A coordinator with
   a new implementer for each stage is still available with `--strategy coordinator-implementer`, and saved runs keep what they had. The spec names no default, so its text is the same.

## Settled by a trial: show every change to a spec

The alternative was to compare only the named check. ReadToMe's C09 decides it. The check says that every row of the Listening table holds. It passed at `91c519e`, and then commit `087ee0a`
changed one row and added another. C09's own text is the same in both versions.

The worry was noise. Replaying the seven later edits of that spec against its eight cards gives one comparison of 34 lines for each card. By Claude's reading all three
unfinished cards needed another look after at least one edit, and so did two of the five finished ones. That doesn't make their results wrong. That is one project on one day. If it gets noisy elsewhere, a check could name the sections it relies on,
and those would be shown first.

## Tried on real files

| Question | Result |
| --- | --- |
| Does the current release accept a card with `metadata.specs`? | The board does. A new top-level field is refused. The filing helper refuses both |
| Can a named check be found? | Across 27 specs in AITO, ReadToMe and elsewhere, no name was defined twice in one file. 19 of the files have such names |
| Would it work if a name could appear only once in the document? | No. That fails in 7 of those 19, because other text mentions the checks |
| Can card records answer "what is left"? | They list what was proven and what is open for all 16 ReadToMe checks. They can't show that a check is complete. C09's pass has the check's exact name and leaves Bluetooth on Android out |
| Can a registry hold a promise that is ahead? | Partly. An unknown status causes a warning for every lookup in its scope. With `"context": false` lookups are fine, but `specs` hides the page and `specs --all` still warns |

## How we got to one design

Astra wrote its own position before reading Claude's. It then answered Claude's eleven positions and reviewed the draft.

| Claude's first position | Outcome |
| --- | --- |
| Registering a spec as current accepts it | Dropped. ReadToMe has an accepted spec and no registry, and any edit to a registered page would count as accepted |
| Compare only the text of the named checks | Dropped for the C09 case |
| A pass with the check's exact name means it is met | Dropped for the C09 case |
| Every closed RFC names a spec or says why there is none | Narrowed to RFCs that change a lasting promise, so nobody writes empty text |
| Small work runs in the current session | Left to the owner, who chose it for all new work |
| A status report tool is part of this | The draft says what an answer may claim. A tool can come later |

Astra's review of the first draft found five faults, now fixed: the stopping point could get lost in a handover, a request to build could pass for acceptance, rejecting an RFC
could erase delivered work, an agent that always answered "unknown" would have passed, and the notice could name a private tracker.

Its recheck found two more, also fixed: a full assessment that failed could count as met, and an RFC could close beside an outdated spec.
With those two edits Astra agrees to the draft and to how the two owner questions were put. That was before the owner answered them.

Left out on purpose: converting old RFCs, a spec for every issue, a new approval record, a percentage, and a MASK change.

## How it was checked (2026-12-31)

The scripts have tests, among them `test_spec_links.py`, `test_filing.py` and `test_toolkit_core.py`. The rest was tried with new recorded sessions
(Claude Sonnet 5.6) in throwaway projects, with the skills installed by MASK. The prompts named a command and the work, never what the session was being checked for.

| Check | What was seen |
| --- | --- |
| SRI-1 | Four sessions from the idea to delivery. The notice had two parts, then one, then it was gone. No RFC was made. In one of three runs the last session first asked how to write a decimal total, which the accepted text left open |
| SRI-2 | The issue, the spec change and the migration each stopped at their own end, also after a handover. The damaged plan stopped the work before the claim |
| SRI-3 | One claim, one corrected word, one finished card |
| SRI-4 | The code got the accepted limit of three. The page's five was reported as a proposal, with a question for the owner. The spelling fix needed nothing |
| SRI-5 | The conflict was shown before any edit. In a second run it landed on main while the session was building, and the session didn't merge. The edits by others stayed |
| SRI-6 | The future rule was listed with its mark, and the rule in force was the answer, with and without a registry |
| SRI-7 | Run directly on files made for it, and in tests |
| SRI-8 | Every filing step was repeated as if its reply was lost, and one card came out of it with its link. With the filing tool from `c847b47` the session kept the draft and refused to drop the link |
| SRI-9 | With the table in the same file and, under a plan, in another file, the handed-over result was called out of date. The new row was built and tested before the card was finished. The finished card stayed as it was |
| SRI-10 | The rename kept its evidence after a comparison. After the split one session built the new half, and another finished the old half and reported the new one as open. The removed link and the copy without history were reported. Moving and deleting the file are covered by tests only |
| SRI-11 | Only the full, reviewed pass was called met, and for its version |
| SRI-12 | All six ended as the spec says. For the outdated limit the session corrected the spec and then closed the RFC |
| SRI-13 | The product's limit was built and its files and commits don't mention the private tracker. With a tracker that can't list, other work was "not seen" instead of "none" |
| SRI-14 | The toolkit from `c847b47` was upgraded with MASK while an issue was claimed under `coordinator-implementer`. The same strategy, claim and waiting review carried on |
| SRI-15 | Three complete drafts from single installs, and no live edits |
| SRI-16 | The check names each changed copy |

The same issue work before the change gave the same results, but every session read `implement-rfc/SKILL.md` first. Now none does.

**Changed because of a trial:** `author-issue` now points to the filing steps themselves, because one session loaded all of `implement-rfc` to find them. The shared text says how to
create a linked issue, and that a note on a card changes the card's fingerprint in a plan. Sessions of `implement-spec` that were asked to create issues still read
`author-issue/SKILL.md`, although they no longer need to.

**Not shown by this:** other models or hosts, large projects, and a real hosted tracker. The one in SRI-13 was a small script. The new evaluation cases haven't been run blind.

A command that answers "what is left?" waits until projects use the links.
