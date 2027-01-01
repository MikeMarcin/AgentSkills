# Specs, RFCs and issues: notes on the spec

Outside the contract, which is [specs-rfcs-issues.md](../specs/specs-rfcs-issues.md).

- **Accepted:** by the owner on 2026-12-31, as written. The accepted text has SHA-256
  `55c6ed6be2e13a332d784439cac3d1c02c8b1fffd22fb5b9eba9b937745ecdf4`. It is the file without the notice at the top.
- **Written against:** AgentSkills `c847b47`.
- **Written by:** Claude, with GPT-6.3 Astra (xhigh) as design partner and reviewer.

## What changes from today

| Today | With this spec |
| --- | --- |
| `implement-spec` and `implement-issue` send the agent to `implement-rfc`, whose text for specs is 53 words | Each has its own steps and stopping point, and shared steps are read directly |
| `author-spec` sends the agent to `author-rfc`, which sends the result back | `author-spec` has its own steps |
| Shared procedures live in `skills/implement-rfc/references/`. Only scripts and schemas are in `spec-toolkit-core` | Shared rules have one source in `spec-toolkit-core`, and the sync script covers them too |
| `draft.py` has no way to name a spec, and `file_issue.py` refuses a card that does | Both carry the link |
| An ordinary plan binding doesn't notice a changed spec. Only the `threaded` recipe checks for that | Every way of working shows the change |
| No closing step mentions the spec | An RFC that changed a promise waits for it |
| `agent-docs` has no status for an accepted promise that is ahead of the code | It can list one without a warning |

**Dropped:** forwarding as the way the spec and issue commands work. Existing calls give the same results, so callers
change nothing. The tests and evaluations that require the detour (`test_spec_names.py`, `verify_toolkit.py`, and `required_reads` in `evals/`) need to check the outcome instead.

**Not changed:** the card and plan formats, schema names, `.mask/skill-config/implement-rfc/`, and where the scripts are installed. They stay in the
`implement-rfc` package, because MASK has no dependencies between skills and three copies would be worse.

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

Not tried: new sessions following new instructions, interrupted work across an upgrade, and any external tracker.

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

## Order of work

1. **`implement-issue` alone.** First record a new session that gets one issue of two, is interrupted and resumes (SRI-2), and one that fixes a typo (SRI-3). Then change that
   command, the shared instructions and handover it uses, and the tests that conflict. Try an upgrade in the middle of work before moving more.
2. The three drafting commands on their own.
3. `implement-spec` with links through filing, and changes to a spec shown during work.
4. Closing an RFC.
5. The registry's mark for promises that are ahead. This is independent of the rest.

A status command waits until projects use the links.
