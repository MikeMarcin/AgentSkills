---
schema: "implement-rfc.card.v1"
id: "ASK-0148"
title: "Refresh grilling questions and pack-local glossary guidance"
status: "Done"
rfcs: []
depends_on: []
metadata: {"baseline":"2edbce8","requested_on":"2026-12-02"}
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"e3e81507a8e62f9a3fc3e6358b772fa83412df61","evidence":{"kind":"observation","detail":"Focused instruction review covered a yes/no recommendation, a choice among several named options, and an unanswered recommendation. An explicit yes accepts the first; named alternatives and the existing explicit-answer rule cover the others. The change is in the shared grill-me entrypoint used by grill-rfc."}},{"criterion":"AC2","outcome":"pass","revision":"e3e81507a8e62f9a3fc3e6358b772fa83412df61","evidence":{"kind":"command","detail":"Reviewed the changed pack-local glossary rule and upstream credit for both ports. The two existing author-rfc tests passed with local MASK, covering passive package validation and portable handoff. The disposable RFC bundle verification passed against this source revision. Documentation and scoped board validation reported 22 RFCs, 148 cards, and zero violations. The source diff check passed."}}]
---

# Refresh grilling questions and pack-local glossary guidance

Maintain the skills delivered by
[RFC-ASK-0015](../../rfcs/RFC-ASK-0015-portable-rfc-authoring-and-grilling.md).
The owner approved porting the two upstream recommendations.

Own `skills/grill-me/SKILL.md`, `skills/author-rfc/references/artifact-contract.md`
and their upstream credit in `docs/development/skill-provenance.md`.

## Acceptance

- AC1: A yes/no question makes an explicit yes accept its recommendation.
  Multiple viable choices can still use named options. Unanswered questions stay open.
- AC2: Pack-local definitions bold mentions of other defined terms and explain
  their relationships in prose. Source credit and package validation cover both edits.
