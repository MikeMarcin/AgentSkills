---
name: formal-verification
description: Scope or evaluate state-space model checking and machine-checked proofs for software properties. Connect counterexamples and checked results to real code.
---

# Formal verification

Keep the invoking task's authority. In design or drafting, reason in chat
or the requested draft. Do not run project code, install tools or edit
the project without authority. The project owns tool choice, artifacts,
budgets, run triggers and enforcement.

## Decide what extra evidence is worth buying

Start with one observable promise, its owner, a real caller and the
smallest failure and supported case. Compare a stronger API, a direct
test, property or differential tests and bounded exploration. If one
suffices and formal work is optional, stop there. For a considered
deferral, give the deciding check and a reason to revisit. Routine work
needs no formal step or opt-out record.

Use an exploratory check to inform a decision. Only an explicit adopted
requirement makes formal evidence mandatory. Preserve that requirement
if the tool is missing. Never silently replace it with a weaker test.
A real violation of the contract matters even in an optional experiment.

## Bound the claim

State what must always hold or eventually happen, which initial states,
inputs and actions are allowed, and what is assumed about the environment,
fairness and failure. Identify omitted behavior. Choose the smallest
method that could change the decision. A finite state model (for example
TLA+ with TLC) can explore ordering and retries. A proof assistant such
as Lean can check a theorem under explicit hypotheses. Identify which
arithmetic is represented. Real-number identities alone say nothing about
compiler, SIMD or floating-point edge cases.

Before execution set a stop condition within the available CPU, memory,
disk, time and agent context budget. Account for maintenance and default
build cost. Prefer an existing project command. Keep exploration separate
from ordinary builds and CI unless the project explicitly opts in.
Keep exploration scratch outside the checkout in disposable storage.
If tool acquisition is authorized, pin and verify its source and version.

## Test the connection to production

Show that the passing check reaches the schedules or fault paths it
claims to cover. Count witnesses or covered actions after any state
reduction, which can merge away the schedule that matters. Inspect
deadlock and fairness assumptions. For proofs, inspect dependencies, axioms
and unfinished obligations. Establish that the hypotheses can hold
together, for example with a witness. If the claim is impossibility,
check the surrounding domain and the premise being ruled out.

Break the relevant rule in isolation and require the predicted property
failure. An unrelated tool error tells you nothing. Run the nearest
existing test against the same fault. If it already fails for this rule,
the extra method found nothing new there. Separately map states, actions
and outcomes to public calls. Check a supported case and the real behavior
the abstraction omits, including intermediate results.

Minimize a counterexample and replay it against real code. Identify the
first difference. Distinguish an implementation defect from a missing
assumption, an abstraction gap or an undecided requirement. Preserve
confirmed defects as cheap regressions runnable without the solver where
possible. Check the repaired behavior and retain the failing control.
Never infer implementation correctness from a model alone.

## Report and revisit

Use the existing handoff or acceptance record. Give the property, revision,
model or theorem and configuration, tool version and reproduction command,
bounds and assumptions, result and negative control. Record the production
paths, symbols, actions and checks mapped, with known omissions and actual
observations. State what change would invalidate the correspondence.
Distinguish bounded exploration, proof under hypotheses, sampled testing,
a counterexample and inconclusive work. State what remains unverified.
A timeout, skipped run or missing tool cannot pass a required check.
Link a retained artifact to the owning behavior. Revisit when its semantics,
assumptions, bounds or code mapping change. Reuse unaffected evidence.
