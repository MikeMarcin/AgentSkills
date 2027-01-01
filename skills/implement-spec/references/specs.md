# Working with a spec

A spec says what people and callers can rely on. Look it up in the product's repository. A file with the same name in a
private tracker is never a stand-in.

## Is this text accepted?

Accepted means that somebody with that authority agreed to identifiable wording, or to an exact change to a known version.
Find that decision: the user's words in this task, or the commit, issue, RFC or review that records it.

- Being on main, in a registry, under a revision number or marked "accepted" on the page proves nothing by itself.
- Compare the live text with what was accepted, for example with `git log -p -- docs/export.md`. An edit that changes the promise
  and has no decision of its own is a proposal. Build from the accepted text and report the edit. A spelling fix needs no decision.
- Permission to try or build something from a draft doesn't accept the draft.
- Record a new acceptance where the project keeps decisions, or in the message of the commit that puts the text in place: who, when, and
  the exact version.

## Put an accepted change in place

Compare the change's base with the live spec before you write it, and again just before you integrate. Keep both changes if they
fit together. Git can merge two that contradict each other, so read the merged promise. Where they conflict, show both results, hold only
that part and ask whoever accepts specs here.

If the code doesn't keep the promise yet, put a notice at the top of the page. Say which promise is ahead and what applies
today, and link to the missing work if the page's readers may see it. Never name a private tracker there. Remove each part of the
notice in the change that makes it true.

In an `agent-docs` registry, a page that doesn't apply at all yet has the status `ahead`. A page that is partly ahead stays `current` with its notice.

## Link work to a spec

A card names the specs it serves: `metadata.specs: [{"path": "docs/export.md", "checks": ["EXP-3"]}]`. Both the link and its
checks are optional. A link without checks, or an older `metadata.spec`, only means related work.

To create such a card, run the script `draft.py` of the installed `author-issue` package, with `--spec docs/export.md#EXP-3`, and
file the draft as in **Individual filing** in `TOOLS/references/bookkeeping.md`. `draft.py --help` names its other arguments.
Without that package, name the gap and ask for the issue.

A check is defined once in its file, where its name leads a table row or a bold list item. Numbered items have no name to refer to.
Read the full text with `TOOLS/scripts/spec_links.py --repo-root ROOT checks docs/export.md EXP-3`. It reports a missing or repeated
definition. Don't guess which one was meant.

Record a result with the product version, the spec's path and version, the check's name and what was exercised, such as "PDF citations on macOS".

## When the spec changes during work

```sh
python3 TOOLS/scripts/spec_links.py --repo-root ROOT compare ISSUE
python3 TOOLS/scripts/spec_links.py --repo-root ROOT compare --spec docs/export.md#EXP-3 --base START
```

Run it when work is assigned or resumed, when a result comes back and before you accept it. The first form takes the
original link and the start from the commit that claimed the card. Use the second when there is no card in Git, with the
product commit the work started from. Add `--also FILE` for anything else the check relies on.

Exit 2 means something changed or the earlier version is missing. A check can change meaning while its own words stay the same: "every row of
the table" changes with the table. Decide what it does to this work. Redo or hold the affected part and go on with the
rest. Then put the `specs_reviewed` value it prints in the acceptance file. Without it `finish` refuses.

- Your own edit to the spec shows up too. Check that nothing else came with it.
- After a rename, split, move or removal, compare the old and new meaning before you reuse evidence. Say that you did.
- If the earlier version is missing, say that it's unknown whether the evidence still applies.
- A finished issue keeps its result for the version it was made with. Don't reopen it.

An older package has no `spec_links.py`. Compare the whole spec and what its checks link to with `git diff START -- FILE ...`.

## Say what is left

For each check give what was proven, in the words of the result and for which version; what failed or is waiting; what has changed since;
and which work is open. Find the work by searching the tracker's cards for the spec's path, finished ones included. Say where you looked, and what
the tracker couldn't show. Ask an external tracker only for what it supports, and write nothing to it.

A check is **met on a version** when an authorized assessment found that all of it passed there, including every required review.
Say that, and keep it apart from what is known about today's version. These don't make a check met:

- some parts that passed, or a result that carries the check's name but covers less than its full text
- an assessment that was finished but failed, or whose review is still waiting
- having no open issues

The same name in two files is two checks. Give no percentage. A spec without named checks has none to report, which isn't the same as met.

## Close an RFC

The project's normal closing steps come first, with evidence for every required criterion. Then ask whether a lasting promise changed.

- **Yes:** the spec and its checks match what was integrated. Read them against the delivered behavior. A spec that exists can still describe the
  old behavior. Use an accurate one as it is, and write a missing one. The RFC stays open until that is done.
- **No,** as in a one-time migration: nothing is needed, not even a note.

A promise outside the RFC doesn't keep it open. Rejecting or replacing an RFC doesn't deliver it. What was already delivered
stays delivered, and the rest is named as dropped. An RFC adopted before its project had specs keeps its own criteria as the contract.
