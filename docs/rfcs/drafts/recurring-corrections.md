# Prevent recurring failures in spec-driven development

Implemented in the canonical AgentSkills sources. The diff below records
the standing changes approved against AgentSkills `2c5163ce95bb`.

When reviewers keep catching the same mistake, the next contributor should be able
to avoid it or get a useful failure from a check they already run. A single
serious failure can justify the same attention. Keep ordinary changes cheap.

## Where the decision belongs

[Design](../../../skills/design-spec/SKILL.md) can compare remedies.
[Authoring](../../../skills/author-spec/SKILL.md) also works without a design
conversation, so the proposal covers its shared grounding step.
[Implementation](../../../skills/spec-toolkit-core/SKILL.md) already routes
engineering decisions and verification through common instructions. Put the
choice there once for all strategies. Each project owns its tools, thresholds,
exceptions and enforcement points.

## Approved Markdown diff

```diff
--- a/skills/design-spec/SKILL.md
+++ b/skills/design-spec/SKILL.md
@@ -36,4 +36,9 @@
   miss and check which item came back.

+When a correction recurs or a serious failure exposes a gap, trace one
+failure and a similar case that must keep working. Could the owner prevent
+the mistake at the API, or could an existing check catch it earlier?
+Include the cost to callers and to people making unrelated changes.
+
 Start with reading or an in-memory example. Offer a probe if cheaper than
 more debate. Running project code or building a prototype needs separate authority.
--- a/skills/author-rfc/SKILL.md
+++ b/skills/author-rfc/SKILL.md
@@ -37,4 +37,8 @@
 of cross-component promises and check the receiving end.

+When a failure recurs or exposes a serious gap, carry it and a similar
+supported case into the observable checks. Say where each result must be
+visible. Keep proposed tooling outside the contract unless required.
+
 For a changed premise, update only affected requirements, checks and artifacts.
 Reopen only dependent choices and confirmation. Keep each open comparison
--- a/skills/implement-rfc/references/engineering-contract.md
+++ b/skills/implement-rfc/references/engineering-contract.md
@@ -21,4 +21,15 @@
    interruption, refresh the current frontier on the existing closeout: candidate,
    paths, diagnosis, checks, commands/owners, remaining obligations and next step.
+
+   When a correction recurs or a serious failure exposes a gap, fix the cause
+   within scope. Prefer a type or API that rules out the mistake when it fits
+   existing callers. Look for an existing diagnostic, rule or test to enable
+   or extend. Test behavior when execution decides the result. Add machinery
+   only when the extra coverage warrants its cost. Where the distinction
+   needs judgment, explain the deciding case where the choice is made.
+
+   Reuse the failing and valid cases from the brief or recover them from
+   the caller. If prevention needs wider authority, keep the gap
+   in the existing handoff. Routine work needs no extra step.
 4. **Accept.** Apply [Verification and closeout](verification-and-closeout.md): the
    authorized owner judges all bound obligations/exits against real evidence. Required
--- a/skills/implement-rfc/references/verification-and-closeout.md
+++ b/skills/implement-rfc/references/verification-and-closeout.md
@@ -20,4 +20,14 @@
 features disabled. Choose these checks for the claim, not a universal test matrix.

+For a safeguard, show that the original failure is prevented or detected
+and the supported case still works. During review, try a likely bypass or
+false alarm. At integration, verify that the claimed path actually ran
+on the candidate or reuse evidence covering those inputs. Distinguish
+a skipped check from a pass. Keep policy and commands in the project.
+
+The engineering owner judges the result. A coordinating agent can track
+it from the existing handoff with the revision, outcome, evidence pointer
+and any uncovered scope. Preserve the selected recipe's authority.
+
 Mutation-capable qualification uses the explicit disposable roots and live-state
 comparison in [Qualification guard](qualification-guard.md). Record the limits of
```

## Checks for the proposed instructions

Use [design case 6](../../../evals/design-spec.json) as a starting point.
In the [recorded trial](../../development/design-spec.md#trial-observations)
an author proposed checking the archive through a scanner that only read
current receipts. A test for a missing code could pass without reaching
the archive.

- **Design and direct authoring.** Give the two entry points the same correction
  separately. With archived codes `Ab7` and `ab7` identifying different
  receipts, both preserve exact identity. The design compares the existing
  read operation with a new index. The draft specifies which receipt to
  return and preserves current lookups. Neither step executes a test.
  If the owner already offers exact lookup and only the caller bypasses
  it, routing that caller through the existing operation plus a regression
  test suffices. A second index would need a separate reason.
- **Implementation and review.** In a fixture for an approved scanner change,
  make the archive return the wrong receipt. The regression test must fail
  even though lookup succeeded. Restore exact lookup and check both codes
  and a missing code. If the scanner bypasses the archive, an archive-only
  test cannot establish scanner behavior. No lookup may resend a receipt.
- **Integration and resumption.** Remove the regression test from selection
  while keeping the runner successful. The engineering owner reports the
  uncovered claim. The [coordinator](../../../skills/spec-toolkit-core/references/strategies/coordinator-implementer.md)
  can route the gap from the handoff without reading the transcript or
  redoing the review. Restore selection and rerun only affected checks.
- **Proportionality.** A routine rename adds no report, review round or
  tooling. A fix outside the mandate stays a proposal. An ambiguous convention
  stays a judgment call when a rule would also reject supported uses.

The paired prompts are in the [design](../../../evals/design-spec.json) and
[direct authoring](../../../evals/author-spec.json) suites. The shared
[implementation suite](../../../evals/implement-rfc.json) covers review and
handoff. The [disposable scanner](../../../evals/design-spec/receipts) runs
from the repository root with:

```sh
python3 -B -m unittest discover -s evals/design-spec/receipts -v
```

Use a copy of the fixture for the controls above. Select only
`test_current_receipt` to simulate a green run that omits the archive check.

## Choice to revisit

Try the paired case through the [existing evaluations](../../../evals/README.md)
before adding any new handoff field. If a fresh owner loses the distinction
after resuming, inspect the first handoff that dropped it. Prefer tightening
that instruction while the existing evidence can represent both outcomes.
