---
schema: "implement-rfc.card.v1"
id: "ASK-0208"
title: "Share one secret scanner as a skill"
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py on macOS arm64: staged, tracked, history and folder scans found the synthetic token without printing it, including a deleted zip and a file with a zero byte."}},{"criterion":"AC2","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py: damaged archives, missing files, shallow or missing history, an unpinned program, refused configs and a refused sandbox all exited 2."}},{"criterion":"AC3","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py test_scanner_has_no_network: the profile blocks the network, and a sandbox that prevents it stops the scan."}},{"criterion":"AC4","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py test_secret_in_a_file_name_is_hidden: two tokens in one name and one in a folder name were hidden."}},{"criterion":"AC5","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"command","detail":"skills/secret-scan/tests/test_secret_scan.py test_project_config_cannot_weaken_the_scan and test_project_rules_apply_in_every_mode."}},{"criterion":"AC6","outcome":"pass","revision":"e540b0242305cf1973b01aa19ecafbc1fc2db179","evidence":{"kind":"observation","detail":"all: 0 findings in 1480 tracked files and in history, with one fake password excused. The installed hook blocked a synthetic token. A disposable MASK consumer also blocked it and failed closed with the skill removed."}}]
---

# Share one secret scanner as a skill

## Scope

Add `skills/secret-scan/`: one pinned BetterLeaks wrapper to replace the separate
copies that projects maintain. Consumers call the installed script directly.
Their detectors and exceptions stay in `.mask/skill-config/secret-scan/config.toml`.
Use it on this repository first. Moving other projects is separate work.

## Acceptance

- AC1: Staged, tracked, history and folder scans find a synthetic secret, and
  never print it. History includes deleted archives and files holding zero bytes.
- AC2: Skipped input, a missing or changed scanner, a rejected project config and
  an unavailable macOS network block all exit 2, never 0.
- AC3: On macOS the scanner runs without network access.
- AC4: A secret in a file name is hidden from output. Its folder, rule and commit
  remain.
- AC5: Project config can add detectors and exact file-and-value exceptions. It
  cannot replace the defaults or exempt a whole file or rule.
- AC6: This repository's tracked files and history are scanned, and its
  pre-commit hook blocks a synthetic secret.
