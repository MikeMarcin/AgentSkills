---
schema: "implement-rfc.card.v1"
id: "ASK-0225"
title: "Make a rejected capability testable in design and drafting"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"7490e03d94f259c275008e3a737d00d69dcb6d60","evidence":{"kind":"observation","detail":"Both entry paths now ask for a failing input, a minimal owner change, caller responsibilities and a distinguishing comparison before bypassing a near fit. The refusal and successful-call-with-wrong-margins cases exercise the distinction. Manual example grading passed."}},{"criterion":"AC02","outcome":"pass","revision":"7490e03d94f259c275008e3a737d00d69dcb6d60","evidence":{"kind":"observation","detail":"The design case preserves the choice and test after switching from live proofing to one static proof. The local styling control keeps the choice with its caller. Default skill reads remain one and two respectively. Design instructions changed from 3550 to 3191 bytes and standing drafting from 5017 to 4948 bytes. Agent Docs is conditional."}},{"criterion":"AC03","outcome":"pass","revision":"7490e03d94f259c275008e3a737d00d69dcb6d60","evidence":{"kind":"observation","detail":"The catalog and 14 scorer tests passed. MASK validated and installed exact candidate packages in two disposable consumers, including standalone design and direct standing drafting. The same Agent Docs installation found distinct design rules and reported a forced budget limit. Three hand-graded examples passed and three negative controls failed as intended. No live model inference or native host loading was exercised."}}]
---

# Make a rejected capability testable in design and drafting

In three trials the author found an existing renderer and its limitation.
“Support custom materials” still left the implementer without an operation
to compare against applying a local mask. A changed premise and a short
handoff made it easy to lose the comparison.

## Acceptance

- AC01. At a real mismatch, design and direct drafting both identify the
  smallest change the existing owner could make, what stays local and
  what result would change the choice. Reuse a sufficient earlier answer.
- AC02. Preserve open choices through changed premises and short handoffs.
  Routine work and legitimate local policy need no new ceremony or reads.
  Reduce the instructions read on both design and standing draft paths.
- AC03. Exercise a near miss and a legitimate local choice in the portable
  evaluations. Check both entry points with disposable consumers and
  record the limits of any behavioral evidence.
