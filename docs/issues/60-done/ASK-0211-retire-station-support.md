---
schema: implement-rfc.card.v1
id: ASK-0211
title: Retire station support from the skill library
status: "Done"
rfcs: []
depends_on: []
acceptance: [{"criterion":"AC1","outcome":"pass","revision":"ca6e7ceec9afc61c889da9efe578915b9218823f","evidence":{"kind":"observation","detail":"The portable-source validator passed. The documentation gate found zero structural violations and the board audit found no warnings. The catalog has 31 skills and 283 cases. All 14 scorer tests and 81 focused tests of project configuration, audit, issue board, progress and personal bindings passed. The offline driver reported sandbox-related failures in four suites. Scoped reruns passed for the Unix socket board tests, attended-review, wizard and the scanner isolation test. Two Windows tests and twelve optional native review hub tests were skipped."}},{"criterion":"AC2","outcome":"pass","revision":"ca6e7ceec9afc61c889da9efe578915b9218823f","evidence":{"kind":"observation","detail":"With ManageAgentSkills 972aae2 in disposable local Git consumers, verify_rfc_bundle.py checked discovery, install, setup, uninstall, reinstall and upgrade. verify_toolkit.py --rfc-revision c6402be --upgrade-toolkit removed only the retired member from both prior bundles, kept 4 and 11 skills respectively, preserved the active card and project settings and checked all nine roles. The public MASK examples and selected imports passed. A second run at a0190f1 also upgraded the older toolkit from 10d1fb0, before implement-issue shipped."}},{"criterion":"AC3","outcome":"pass","revision":"a0190f109f45b09768846561dd68a0681f89a5dd","evidence":{"kind":"observation","detail":"The installed mask launcher removed the project selection with a reviewed plan. The four surviving locks matched the baseline. Offline role preparation and status --check passed. Isolated launcher tests exercised direct uninstall after catalog removal, bundle upgrade with a manual selection, removal across three targets and preservation of unrelated hooks. The README records the order. No external rollout or native host load was attempted."}}]
---

Desktop clients now handle remote sessions directly. Remove the obsolete
skill, its bundle memberships, launchers, routing instructions and active
follow-up work. Preserve independent MASK fleet operations, native roles,
lanes, local workflows and historical evidence.

- AC1. Verify package discovery, documentation, portable source and evals.
- AC2. Exercise fresh installations and upgrades from both previous bundles
  through MASK. Check the surviving selections and consumer project settings.
- AC3. Verify this checkout's project declaration and lock. Document how to
  retire manual installs, optional hooks and external commands without
  changing other checkouts or the fleet.
