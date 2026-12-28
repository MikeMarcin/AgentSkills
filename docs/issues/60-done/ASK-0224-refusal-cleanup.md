---
schema: "implement-rfc.card.v1"
id: "ASK-0224"
title: "Leave no original behind when acquire-animation refuses"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"833f344b21d69e368fc0f3a7086e98de1d4b043f","evidence":{"kind":"observation","detail":"With synthetic bytes and scratch made read-only right after the link, the old code gave staging-failed with the source and the temporary file left; the new code gives cleanup-failed. Fault tests for a link that reports failure, one failed removal, an interrupt and failures before the link leave scratch empty. The six new tests fail on the old code."}},{"criterion":"AC02","outcome":"pass","revision":"833f344b21d69e368fc0f3a7086e98de1d4b043f","evidence":{"kind":"observation","detail":"A second stage with the same key is refused and keeps the earlier file, its inode, time and bytes. A successful stage gives the same name, bytes, mode and link count as before. Schema, digest and examples are unchanged and scripts/sync_animation.py passes."}},{"criterion":"AC03","outcome":"pass","revision":"833f344b21d69e368fc0f3a7086e98de1d4b043f","evidence":{"kind":"command","detail":"Tests pass for acquire-animation (15) and refine-animation (3), with documentation, privacy, portable source and evaluation checks and the four MASK checks. All suites of scripts/run_tests.py passed on the same patch at 7f4b048, before it was rebased. Evaluation case 3 was checked for format only, not run against a model."}}]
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
