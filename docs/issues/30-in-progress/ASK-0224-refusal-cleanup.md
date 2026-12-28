---
schema: "implement-rfc.card.v1"
id: "ASK-0224"
title: "Leave no original behind when acquire-animation refuses"
status: "In Progress"
rfcs: []
depends_on: []
---

# Leave no original behind when acquire-animation refuses

`stage()` promises that a refusal installs no usable bytes. When the temporary
file could not be removed after the hard link, it refused but left the complete
`<key>.source` in scratch, and the caller had no receipt for it. Refusals also
kept the disk error, with its file name, in `__context__`. The owner approved
publishing the fix before this card was filed.

## Acceptance

- AC01. After a refusal or an interrupt, no file that the call made remains in
  scratch. If the disk refuses the removal, the reason is `cleanup-failed`.
- AC02. An earlier `<key>.source` stays, and a successful stage, the exchange
  records, the schema digest and the receipt do not change.
- AC03. No refusal that crosses the consumer boundary carries the original
  error, in either animation package. Repository checks pass.
