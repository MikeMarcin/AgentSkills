---
schema: "implement-rfc.card.v1"
id: "ASK-0190"
title: "Compose and remove the optional toolkit preset"
status: "Done"
rfcs: ["RFC-ASK-0033"]
depends_on: ["ASK-0167","ASK-0172","ASK-0175","ASK-0179","ASK-0183","ASK-0188","ASK-0189","ASK-0196"]
metadata: {"criterion_coverage":["RFC-ASK-0033-AC02"],"milestone_plan":{"id":"spec-driven-development-toolkit","path":"docs/rfcs/plans/spec-driven-development-toolkit/milestone-plan.json"}}
acceptance: [{"criterion":"RFC-ASK-0033-AC02","outcome":"pass","revision":"6c62cb7abbbc8faa7cd04734d9bf97fc880a8970","evidence":{"kind":"observation","detail":"verify_toolkit.py on 6c62cb7 through MASK 0.3.0, six standalone installs and eight-skill preset, reviewed offline changes in isolated roots, healthy after removal, independent selection and private policy preserved. test_toolkit checked scope and incompatible or unavailable readers. Four live declarations unchanged."}}]
---

# Compose and remove the optional toolkit preset

[Qualify the toolkit in stages and preserve a way back](../../rfcs/RFC-ASK-0033-adoption.md#acceptance) · [adoption-rehearsal](../../rfcs/plans/spec-driven-development-toolkit/MILESTONES.md#adoption-rehearsal) · [Canonical plan](../../rfcs/plans/spec-driven-development-toolkit/milestone-plan.json)

## Scope and acceptance

Own capability discovery, version checks, opt-in adapters and removable preset wiring. Keep private parameters in consumer configuration.

**Required criteria** — RFC-ASK-0033-AC02.

**Verify** — Use the [installation checks](../../rfcs/assets/spec-driven-development-toolkit/ROLLOUT.md#installation-checks) with absent extras, an unsupported reader and a custom user setting. Confirm no silent fallback or leaked fixture data.

**Back out** — Remove preset-owned links only. Verify independent tools, authored config, source files, claims and review history remain intact.
