---
schema: "implement-rfc.card.v1"
id: "ASK-0209"
title: "Prove secret-scan read every byte"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"521feec9a2e2e9761c29cc05cffb30a402e2cfad","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py: a byte count that differs in either direction and a log without its summary exit 2. Text files that start like a database, program or PDF are read, which the scanner alone skipped."}},{"criterion":"AC2","outcome":"pass","revision":"521feec9a2e2e9761c29cc05cffb30a402e2cfad","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py: a two-line finding gives last_line in staged and history scans."}},{"criterion":"AC3","outcome":"pass","revision":"521feec9a2e2e9761c29cc05cffb30a402e2cfad","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py: a filter works on a local- detector and is refused on github-pat."}},{"criterion":"AC4","outcome":"pass","revision":"521feec9a2e2e9761c29cc05cffb30a402e2cfad","evidence":{"kind":"observation","detail":"tracked on macOS arm64: complete on this repository, on one of 15,562 files, and on one of 64,718 files with archives, where all 4,208 findings match the previous version. Genuine PDFs are noted as not read, because their compressed data gave false findings."}}]
---

# Prove secret-scan read every byte

## Scope

Athens checks a release folder with its own BetterLeaks wrapper. That wrapper
confirms that the scanner read every byte, which `secret-scan` does not. Add what
Athens needs, so it can use the skill. Moving Athens is separate work.

## Acceptance

- AC1: A staged, tracked or folder scan compares the bytes the scanner reports
  with the bytes it was given, and exits 2 when some were not read. Every scan
  exits 2 when the scanner does not report that it finished.
- AC2: A finding that spans lines also gives its last line.
- AC3: A project's own detector can have a filter. A default detector cannot.
- AC4: The new check raises no false alarm on this repository or on two others
  that hold images and archives.
