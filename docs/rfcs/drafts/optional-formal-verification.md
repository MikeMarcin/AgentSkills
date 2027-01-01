# Optional formal verification in the specification toolkit

Implemented in the canonical AgentSkills sources against `67b3e94bf572`.

Some promises depend on event orders or input combinations that examples
miss. A small model or proof can help there. It can also pass while the
product is wrong. The toolkit now helps people decide when it is worth
the cost and what the result covers. Ordinary changes stay as they were.

## Where the decision belongs

- [formal-verification](../../../skills/formal-verification/SKILL.md) holds the
  method. It is part of `spec-toolkit` only, works alone and includes no solver.
- [Design](../../../skills/design-spec/SKILL.md) may suggest a check.
  [Drafting](../../../skills/author-rfc/SKILL.md) keeps the property in the
  contract and optional methods out of it. [Grilling](../../../skills/grill-rfc/SKILL.md)
  asks how a cited model could pass while the caller fails.
- [Verification](../../../skills/spec-toolkit-core/references/verification-and-closeout.md)
  and the [checklist](../../../skills/checklist/SKILL.md) keep formal results
  apart from runtime evidence.
- Each project owns its tools, budgets, artifacts and enforcement.

None of these needs the new skill to be installed. The shared engineering
contract is unchanged on purpose. Its text is part of the saved strategy
fingerprint, so an edit there would make existing projects reconcile a
selection for an optional feature.

## What the pilots showed

Two product pilots ran before this was adopted. Their code stays with the
project evidence.

- **A rate limit shared by two peers.** A small enumerator compared an
  independent model with the public C++ API. With the host's own cooldown
  removed from a copy, all thirteen existing tests still passed and the
  enumerator failed on a four-step schedule. That schedule became an ordinary
  test. An earlier version of the enumerator had passed without reaching any
  valid restart, because its state reduction merged "cooled down" with "never
  used". The skill therefore asks for witnesses after reduction and for a
  comparison with the nearest existing test.
- **A command buffer spent by a failed publish.** The whole space is two
  outcomes and two submissions. Direct tests caught both seeded faults, so a
  model was deferred. Concurrent publishers or a retained retry would be a
  reason to look again.
- **An earlier credit model.** At one revision it kept only the last update in
  a batch, so it agreed with a receiver that skipped the others. Separately,
  an older version of the model no longer matched rewritten code. The first is
  a missing mapping and the second is drift. Neither pass could be reused for
  the wider claim.

## Checks

The [new suite](../../../evals/formal-verification.json) covers unreachable
retries, contradictory hypotheses, a missing required tool, an incomplete
mapping, an optional timeout with a real defect and a justified deferral.
Neighboring suites cover direct drafting, resumption, the checklist and
routine work that must not read the skill. The offline tests check the cases
and the grader. They do not show how a model behaves.

[verify_toolkit.py](../../../skills/spec-toolkit-core/tests/verify_toolkit.py)
installs the committed packages through MASK in temporary projects. It covers
standalone use, the smaller bundle without the skill and the upgrade.

## Choice to revisit

If fresh sessions suggest models for routine work, or treat a pass as
runtime evidence, tighten the sentence that led there before adding any
field, stage or schema.
