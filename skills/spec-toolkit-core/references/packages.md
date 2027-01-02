# A spec package

Everything between an agreed design and the first line of code. `author-spec` writes it and `implement-spec` builds it. The
judgment belongs in here, so that whoever hands out the work later has nothing left to decide.

## What is in it

Save it in `<rfc_root>/drafts/<name>/`, or `docs/rfcs/drafts/<name>/` in a project without settings for this toolkit. Use another
place if the user or the project names one. With a private tracker, keep it outside the product checkout.

| File | Holds |
| --- | --- |
| `README.md` | What changes for people, the work, what was decided, what is open and how to start |
| `spec/<path in the repository>` | Each new or changed spec page in full, as it will read once it is accepted |
| `rfcs/RFC-DRAFT-0001-<slug>.md` | One RFC for each part that can be delivered and judged by itself |
| `issues/DRAFT-0001-<slug>.md` | The issues of those RFCs, each with the checks it delivers |
| `milestone-plan.json`, `MILESTONES.md` | The order. Only with more than one RFC, or with stages inside one |

A small change is one page, one short RFC and one issue, without a plan. Don't make more out of it. An RFC that changes no
promise has the same layout without `spec/`, and no `base` is needed for it.

- Every check that is new or changed is delivered by an issue. Link it with `draft_issue.py --spec`.
- An RFC's criteria name the spec's checks instead of repeating them. It adds criteria only for what the spec doesn't say, such as "the old
  setting is migrated".
- The last issue of a part puts it where people use it. A piece that passes its tests but that nothing calls yet delivers no check.
- A comparison that is still open goes into the RFC **and** the issue it affects, with the smallest test that would decide it. So does the
  existing code that the work should use or extend. What is only in the README gets lost when the work is handed out.
- If the project wants a closing card for each RFC, the RFC's last issue can be that card (`--closeout`).

For a plan, follow `examples/milestone-plans/README.md` of this skill. One stage for each RFC is usually right. List the issues as its
work and the RFCs in `scope`.

## Check it

```sh
python3 TOOLS/scripts/spec_package.py check PACKAGE --repo-root ROOT
```

It finds checks without an issue, RFCs without one, broken links between them, and pages that changed in the repository since the base. It
prints the issues in order. Exit 2 means that the package isn't ready. It can't judge whether the work is right, so read that yourself: units,
limits and names agree between page, RFC and issue.

## Accept it by starting it

Starting `implement-spec` on a package accepts the spec text and the RFCs in it, as they are saved at that moment. The README says so
above the command, so nobody has to accept first and then start. Write who accepted what, and when, in the commit that puts the text in place.

It doesn't accept:

- anything, if the person can't accept specs in this project, or says that this is only a try. Say so and stop, unless they
  gave permission to build from the draft
- a part with an open question. That part waits, and the rest goes on

## Bring it in

1. Run the check above. Repair links and numbers yourself. A missing decision goes back to the person.
2. Import it with the **Import** steps of `implement-rfc`: real numbers, cards on the board, the plan adopted. Accepted RFCs get the project's
   status for that. Move a package from the draft area to its place under `assets/` instead of keeping two copies.
   Its start command no longer works there, so put a link to its `LIVE_IMPORT.md` in the README instead.
3. Put the spec text in place as in [Put an accepted change in place](specs.md#put-an-accepted-change-in-place), in the same commit if the
   project allows it.

Without a board, or without settings for this toolkit, say so first and work from the package where it is. Its files are then the
record: set each RFC's and issue's `status`, and note what was proven and for which commit.

If the package is gone from its old place, it was already brought in. Its `LIVE_IMPORT.md` names the real RFCs and issues. Go on from those.

**Only one RFC or issue of a package was asked for:** bring in the whole package so that numbers and links hold, but accept and build only that
part and the spec text its checks need. The other RFCs stay proposed, their issues stay in the backlog and their text stays in the package. If the part needs
something that isn't built yet, name it and stop.
