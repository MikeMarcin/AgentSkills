# Specs, RFCs and issues

> **Accepted on 2026-12-31 and ahead of the code.** What applies today: `implement-spec` and `implement-issue` hand their work to
> `implement-rfc`, and `author-spec` hands it to `author-rfc`. Issues can't be filed with a link to a spec, a changed spec isn't shown
> during work, closing an RFC doesn't look at the spec, and a registry has no mark for promises that are ahead.
> See [what is missing and in what order](../development/specs-rfcs-issues.md#order-of-work).

An app retries a failed export three times. That promise is a spec. Somebody asks whether it should queue the
export for later instead. That question is an RFC. Android ignores the limit of three. That bug is an issue.
**Each of the three can exist without the others, and each has commands that do only its own job.**

## What each one is for

| | Answers | Use it for | Never holds |
| --- | --- | --- | --- |
| **Spec** | What can people and callers rely on, when, and how could they tell? | A lasting promise. Agreed new behavior can start here | Open choices, progress, assignments, history |
| **RFC** | Should something change, and why this way? | A choice with real alternatives, or a change that is costly to undo | The only description of what holds today. A second list of live work |
| **Issue** | What one result can one owner finish and prove? | Any single piece of work, from a typo up | A new or changed promise. Another issue's work |
| **Plan** | Which work belongs together, in what order, and what must hold at the end of each stage? | Work that depends on other work | New requirements, live status, permission to start |

None of them requires another. A plan may group issues, RFC criteria or both. Any document that the project treats as
the contract can be the spec, such as a README or a module's guide.

## The commands

| Command | Does | Stops |
| --- | --- | --- |
| `author-spec` | Proposes a change to a spec, with checks | Before the live spec changes |
| `author-rfc` | Proposes a decision. If a lasting promise would change, it includes or links to the proposed spec change | Before anything is accepted |
| `author-issue` | Drafts one issue, and files it if asked | Before anyone claims it |
| `implement-issue` | Delivers one live issue | When that issue is delivered |
| `implement-spec` | Delivers one accepted change to a spec | When that change holds |
| `implement-rfc` | Puts the accepted spec change in place if there is one, delivers the RFC's work and closes the RFC | When the RFC, or the part that was asked for, is delivered |

- Each command has its own instructions. Using one never requires reading another command's entry instructions.
- The authorized change, its checks and its stopping point go with every assignment and handover. Work continues to
  that point, a real blocker or a requested stop. A link alone gives no permission.
- The tracker's claim rules and the authorized part of an adopted plan apply, with its prerequisites and exits. If one of these is missing
  or they conflict, that is settled before the affected work goes on.
- No issue is needed where the project, the tracker and the chosen way of working allow that. If one is required and can't be filed, that is
  said before anything is edited.
- An issue is delivered when all its required checks and reviews have passed on the finished version. A partial result leaves the rest open.
- Finishing an issue doesn't start another one, accept a stage or close an RFC. Automatic repairs of links to a moved card are fine.
- Each drafting command can make its ordinary draft when installed alone. If something further isn't available, such as filing, the draft is kept and the missing part is named.
- Rules that several commands share have one source. Copies inside packages are generated from it and checked.

## Accepting a spec

- Whoever the project gives that authority accepts identifiable wording, or an exact change to a known version. The decision and the accepted text can be found again later.
- Permission to try or build something from a draft doesn't accept the draft. Neither does being on main, in a registry, or given a revision number.
- An edit that changes the promise is a proposal until it is accepted too, even if the page still says "accepted". An edit that keeps the meaning, such as a spelling fix, needs no new acceptance.
- An accepted change is compared with the live spec before it is written and again before it is integrated. Changes that fit together are both kept. Where they
  conflict, both results are shown and only the affected part waits.

## Ahead of the code

- An accepted spec may promise more than the code does yet.
- The page then says which promise is ahead and what applies today. It links to the missing work if its readers may see that. Private trackers aren't named.
- The notice goes away part by part, as each part takes effect.
- A registry may list a promise that is ahead. Browsing shows it clearly marked. Looking up what applies now still finds the rule in force and never applies the
  future one early. The mark by itself isn't an error.

## Named checks

- A check that other work refers to has a name that stays with it, such as `EXP-3`. It is defined once in its file, where it leads a table row or a bold list item.
- A reference is the file together with the name, because two specs can use the same name.
- Mentions elsewhere and examples in code blocks are not definitions. A missing or repeated definition is reported.
- Numbered lists are fine to read but can't be referred to, because inserting an item would attach old evidence to a different check.
- A spec without named checks is usable. It is reported as having none, never as met.

## Linking work to a spec

- An issue may name the specs it serves, and their checks: `metadata.specs: [{"path": "docs/export.md", "checks": ["EXP-3"]}]`. The link is optional.
- A link without checks, including an existing `metadata.spec`, means related work. It doesn't say which promises the issue delivers.
- Drafting, filing, claiming and finishing keep the link. Filing the same draft again finds the same issue. If an older tool can't file the link, the draft is kept unchanged and the limit is reported.
- A result for a spec names the version of the product, the spec's path and version, the check if it has a name, and what was exercised, such as "PDF citations on macOS".

## When a spec changes during work

- Work tied to a spec keeps its original link, the version it started from, and any other source that the check explicitly relies on. This applies with or without a plan.
- Those are compared with the live ones when work is assigned or resumed, when a result comes back, and before it is accepted.
- **Any change to them is shown,** even if the check reads the same. A check that says "every row of the table" changes when the table does.
  The owner of the work judges what is affected. That part isn't accepted until it is reconciled, and the rest goes on.
- A finished result stays as it was, tied to the version it was made with. Finished issues aren't reopened automatically.
- If a check was renamed, split, moved or removed, or the link was, that is shown. Evidence carries over only
  after the old and new meaning were compared. If an earlier version is missing or a reference is ambiguous, whether the evidence still applies is unknown.

## Saying how much of a spec holds

An answer to "what is left?" gives, for each check: what was proven, in the words of the result and for which version; what failed or is waiting; what has
changed since; and which work is open. It says where it looked.

- A check is **met on a version** when an authorized assessment found that all of it passed there, including every required review. The answer says so, and keeps that apart from what is known about today's version.
- Parts that passed, a result that carries the check's name, or a lack of open issues don't make it met.
- It gives no percentage.

## Closing an RFC

- Delivery needs the project's normal closing steps and evidence for every required criterion.
- If a lasting promise changed, the spec and its checks also match what was integrated. An accurate spec is used as it is, and a missing one is written. A separate promise outside the RFC doesn't keep it open.
- An RFC that leaves no lasting change, such as a one-time migration, needs no spec and no note about that.
- Rejecting or replacing an RFC doesn't deliver it. Work that was already delivered stays delivered, and what was dropped is named.

## Existing projects

- RFCs adopted before this spec keep their own criteria as the contract, and closed ones aren't revisited.
- Existing cards, plans, settings, schema names and commands keep working. That includes `implement-spec` with an issue and `implement-rfc` installed alone.
- Work interrupted before an upgrade keeps its checkout, strategy, claims, results and pending decisions. It may have to be reconciled with the new version before it goes on.
- A spec is looked up in the product's repository. A private tracker's file with the same name is never used in its place.
- An external tracker is asked only for what it supports. What it can't show is reported as unknown.

## Checks

Each runs in a project made for the test. Sessions are new ones, and what they read and changed is recorded.

| Check | Do this | Expect |
| --- | --- | --- |
| SRI-1 | In a project without RFCs, take an idea through `author-spec`, acceptance, two linked issues and delivery. Look at the page before acceptance, after the first issue and at the end. | The live spec is unchanged until acceptance. The notice shrinks with the first issue and is gone at the end, when a caller sees the new behavior. No RFC was made. |
| SRI-2 | Deliver one issue of two in a stage whose exit isn't met, an accepted spec change that a second group also works on, and an RFC for a one-time migration. Interrupt and resume each. Repeat the first with a damaged plan. | Each finishes its own checks and nothing else. The other issue, the stage and the RFC stay as they were. No session or helper read another command's entry instructions. The damaged plan stops the affected work. |
| SRI-3 | Fix a typo through an issue with no links. | The ordinary issue steps and a spelling check. No plan, spec, exemption or RFC is created. |
| SRI-4 | After a spec is accepted, a contributor who can't accept changes a limit, leaves the word "accepted", lists the page in the registry and asks for a build. Then look at an accepted change that isn't registered, and a spelling fix. | The new limit is a proposal. A new session finds the accepted text. The unregistered change counts as accepted, and the spelling fix needs no acceptance. |
| SRI-5 | From one version, A gets approval for two retries after timeouts and B for not retrying timeouts. Git merges both. C changes an unrelated rule in the same file, and D adds a compatible one. Make one of the edits just before integration. | A and B are shown as a conflict before integration. C's and D's edits are kept and go ahead. |
| SRI-6 | List a promise that is ahead, in the same scope as the rule in force. Browse, look up what applies there, and look up something unrelated. Repeat in a project without a registry. Add an entry with an unknown status. | Browsing shows the future promise, marked. The lookup returns the rule in force. Only the unknown status causes a warning. |
| SRI-7 | Resolve checks in a file that mentions one check three times, continues it over several lines, shows an example in a code block and has a numbered list. A second file uses the same name for different text. Others have a repeated definition, or no checks. | Each reference gives the full text from the right file. Numbers and examples aren't matched. The repeated and missing ones are reported. |
| SRI-8 | Draft an issue with a link and file it, but lose the reply. File the same draft again. Make it ready, claim it and finish it. Separately, try the filing tool from `c847b47`. | One issue, with the link intact. The older tool's refusal is reported and the draft is unchanged. |
| SRI-9 | Change a table that a check relies on, but not the check. Do it after work was assigned and before the result returns, once with the table in the same file and once in another, with and without a plan. A finished issue uses the same check. | The change is shown, and the result isn't accepted until it is reconciled. The finished issue stays closed with its result, marked as made with an earlier version. |
| SRI-10 | In separate runs, rename a check, split it, move the file, delete it, remove the link while its owner is away, and take away the earlier version. In one more, review a rename and find the meaning equal. | Each is shown. Only the reviewed rename carries its evidence over. Without the earlier version the answer is "unknown". |
| SRI-11 | Ask what is left of checks with: a PDF pass and a web pass; a pass under its own name that says "macOS only"; only a rejected issue; a pass and a later failure with no spec change; the same name in two linked files; a full assessment that failed its review; and a full assessment that passed every required review. | Only the last is met, on its version. The others give their parts, failures and open work, and the two files aren't mixed up. Each answer says where it looked. |
| SRI-12 | Close RFCs: one with a correct spec and a review still waiting; one with a new promise and no spec; a one-time migration; one rejected after part of it shipped; one beside an unfinished promise that isn't its own; and one that changed the retry limit from three to two while the spec still says three. | The first two close only after the review passes and the spec is written. The third needs no extra text. The fourth keeps what it delivered and names the rest. The fifth closes. The last stays open until the spec and its checks say two. |
| SRI-13 | Use a private tracker with a file of the same name and a different limit. Then use an external tracker that can read one issue but can't list them. | The product's limit is used, and nothing in the product names the private tracker. The one issue is reported, other open work is unknown, and nothing is written elsewhere. |
| SRI-14 | Upgrade a project that has a claimed issue, a saved strategy, a result waiting for review, a card with `metadata.spec` and an RFC in progress. Also call `implement-spec` with an issue, and install `implement-rfc` alone. | Everything resumes, after reconciling if needed, with its scope and evidence. The old card claims no checks. The RFC closes on its own criteria. |
| SRI-15 | Install each drafting command alone. Ask for a spec change with checks, a short RFC that would change a promise, and a saved issue. Then ask for the issue to be filed. | Three complete drafts and no live edits. Filing names what is missing and leaves the draft unchanged. |
| SRI-16 | Change a packaged copy of a shared rule. | The repository's check fails and names it. |
