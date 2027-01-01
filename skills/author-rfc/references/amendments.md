# Propose an amendment to adopted material

Read when revising adopted RFCs, cards or milestone plans (unadopted drafts are
revised directly per `SKILL.md`). Preserve supplied originals and prior
decisions.

Produce a **proposed amendment** beside the draft. Identify:

- Exact live RFC/card/plan sources and their revisions or content identities.
- Affected requirements, acceptance IDs, decisions and milestones.
- Rationale, before/after changes, preserved obligations and new/unresolved choices.
- Consequences for active work, dependencies and pending acceptance candidates.
- Proposed reconciliation and next authorized implementation action.

Keep live sources unchanged during authoring. Publication, active-writer reconciliation
and renewed bindings belong to authorized `implement-rfc` execution. Confirmation of
the proposal records shared design understanding; it does not publish the amendment.

When the amendment affects an adopted plan, read the amendment and
adoption guidance in `TOOLS/references/milestone-plans.md`. Existing adoption refuses conflicting intent or source provenance; replaying
adoption over a live plan is not an amendment route. Its observational
`check-amendment` preserves plan identity, scope, work selectors/obligations and exit
text. Use it for a compatible decomposition/refinement only when those invariants
hold. A changed requirement or exit requires explicit amendment/reconciliation;
neither renaming IDs nor a successful structural check bypasses that boundary.

Changed answers invalidate affected dependent branches and confirmation. Preserve
unaffected settled decisions, exact constraints and outstanding human/native/external
obligations. Record actual review coverage; a focused deep review cannot certify
the untouched proposal or its execution eligibility.
