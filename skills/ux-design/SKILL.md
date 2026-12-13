---
name: ux-design
description: Design, implement or critique interfaces and interaction flows for web, mobile, desktop, Qt, games, editors and developer tools.
---

# UX design

Identify the user's task, the actual content, supported inputs and display
range. Inspect neighboring screens, tokens, assets and framework conventions.
For a new surface choose a visual direction grounded in the product. For a
redesign name the friction and preserve familiar behavior that works. Keep
component fixes local. For critique, connect each visible problem to a task
and a concrete correction. Edit only when requested.

## Choose the relevant references

Read the matching platform and any relevant specialization before designing
interactions. For example, a Qt editor uses desktop, Qt and editor guidance.

| Surface | Guidance |
|---|---|
| Browser, including mobile web and generated HTML | [Web](references/web.md) |
| Phone or tablet application | [Mobile](references/mobile.md) |
| Desktop, including embedded web shells | [Desktop](references/desktop.md), plus Web for embedded pages |
| Qt Widgets or Quick | [Qt](references/qt.md) and Desktop |
| In-game HUDs, menus and interactions | [Game UI](references/game-ui.md), plus [Roblox](references/roblox.md) for experiences |
| Editors, inspectors and developer tools | [Editors and tools](references/editors-and-tools.md) and the applicable toolkit |
| Dear ImGui or similar tools | [Immediate mode](references/immediate-mode.md) and Editors |
| Roblox Studio plugins | [Studio plugins](references/roblox-studio-plugins.md) and Editors |

## Compose with real content

Decide what someone should notice first, act on next and consult later.
For substantial work describe the layout and key interaction briefly. Match
approved mockup measurements. Use real objects and long realistic labels,
counts and translated strings. Identify sample data honestly.

Use typography, alignment, spacing and imagery to show relationships.
Choose one clear emphasis for the current task. Fit the product's visual
language and inspect icons at their actual size. Check rendered contrast,
including text over highlights at fractional scale. Reinforce status colors
with labels or shapes. Preserve text scaling and reduced motion.

Keep working rows focused on the label and control. Put secondary explanations
and shortcuts in accessible disclosures. Give icon buttons accessible names
and tooltips. In narrow panels wrap controls, expose full truncated names
and prevent unintended sideways scrolling. Keep actions stable under the
pointer as data, messages and restored layouts arrive.

## Complete and verify the interaction

Show the affected object, current state and outcome. Distinguish loading
from empty data. Acknowledge navigation immediately, show progress for slow
work and allow cancellation where supported. Explain disabled actions and
preserve input through recoverable errors.

Give essential actions a discoverable route for every supported input.
Keep semantic structure, focus order, visible focus and prompts consistent
with the task. Connect enabled controls to real behavior. Identify mock data
or unavailable dependencies.

Run the surface at representative sizes and scale. Exercise the primary path
and a boundary case, including intermediate states where users may stop.
Reproduce supplied screenshots before comparing. Inspect the full composition
and individual controls. Check the direction and magnitude of visible effects,
such as where a drag moves the viewport. Fix observed issues and recheck.

Show rendered changes with screenshots. Report exercised interactions, code
checks and unavailable runtime, device or input coverage separately.
