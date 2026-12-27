---
schema: "implement-rfc.card.v1"
id: "ASK-0211"
title: "Design and package application icons from editable SVGs"
status: "Done"
rfcs: []
depends_on: []
metadata: {"criterion_coverage":["AC01","AC02"]}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"4cd29d85ade184abc3a34e190fc03f7ba0127e04","evidence":{"kind":"observation","detail":"Added the icon-design skill, editable beacon example, export recipes, catalog entry and evaluation cases. The catalog, skill validation, portable source and documentation checks passed."}},{"criterion":"AC02","outcome":"pass","revision":"4cd29d85ade184abc3a34e190fc03f7ba0127e04","evidence":{"kind":"observation","detail":"The four icon unit tests passed. The selected imports test installed the committed package into two disposable MASK consumers and regenerated both icons. Native macOS 27 checks reproduced the small gray backing on five original dark icons and verified the repackaged assets across 14 point sizes at 1x and 2x."}}]
---

# Design and package application icons from editable SVGs

- AC01. Add icon-design to the catalog with guidance for drawing, refining and preserving an icon family, portable SVG export and native Mac checks.
- AC02. Exercise the packaged helper on independent projects, check the catalog and cover invalid inputs, stale files and small display sizes.
