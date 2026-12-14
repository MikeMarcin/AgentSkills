---
name: ux-design
description: Design, implement or critique user interfaces (UI) and interaction flows for web, mobile, desktop, Qt, Roblox, games, Dear ImGui, editors and developer tools.
---

# UX design

Identify the user's task, actual content, supported inputs and display range.
Inspect neighboring screens, tokens, assets and framework conventions. Preserve
familiar behavior that works; keep component fixes local. For critique, connect
each visible problem to a task and a concrete correction, and edit only when
requested.

## Choose the relevant references

Before designing, implementing or critiquing, read **only** the row(s) that
match the surface. For example, a Qt editor reads Desktop, Qt and Editors.

| Surface | Guidance |
|---|---|
| Browser, including mobile web and generated HTML | [Web](references/web.md) |
| Phone or tablet application (non-game) | [Mobile](references/mobile.md) |
| Desktop, including embedded web shells | [Desktop](references/desktop.md), plus Web for embedded pages |
| Qt Widgets or Quick | [Qt](references/qt.md) and Desktop |
| In-game HUDs, menus and interactions (including mobile games) | [Game UI](references/game-ui.md), plus [Roblox](references/roblox.md) for experiences |
| Editors, inspectors and developer tools | [Editors and tools](references/editors-and-tools.md) and the applicable toolkit |
| Dear ImGui or similar tools | [Immediate mode](references/immediate-mode.md) and Editors |
| Roblox Studio plugins | [Studio plugins](references/roblox-studio-plugins.md) and Editors (not Roblox experiences) |

## Compose with real content

For substantial work, describe the layout and key interaction briefly. Match
approved mockup measurements. Use real objects, long realistic labels, counts
and translated strings; identify sample data honestly.

Choose one clear primary emphasis per task, inspect icons at actual size and
check rendered contrast — including text over highlights at fractional scale.
Reinforce status colors with labels or shapes. Preserve text scaling and reduced
motion.

Keep working rows focused on the label and control: move internal vocabulary,
digests, raw payloads and secondary explanations into collapsed disclosures or
logs. Give icon-only buttons accessible names and tooltips. Expose new
capabilities as explicit actions rather than mode toggles that silently change
what the next gesture does. In narrow panels wrap controls, expose full
truncated names and prevent unintended sideways scrolling. Keep actions stable
under the pointer as data, messages and restored layouts arrive.

## Complete and verify the interaction

Show the affected object, current state and outcome. Distinguish loading from
empty data. Acknowledge navigation immediately, run slow work off the UI thread
with progress and cancellation where supported, explain disabled actions and
preserve input through recoverable errors.

Provide a discoverable route to essential actions for every supported input,
keep semantic structure and visible focus consistent with the task, and connect
enabled controls to real behavior (identifying mock data or unavailable
dependencies).

Run the surface at representative sizes, scaling and themes, exercising the
primary path, boundary states and intermediate stop points. Reproduce supplied
screenshots before comparing, inspect both full composition and individual
controls, verify the direction and magnitude of visible effects (such as drag
movement) and confirm each claimed visual state actually appears in its
captures. Fix observed issues and recheck.

Show rendered changes with screenshots. Report exercised interactions, code
checks and unavailable runtime, device or input coverage separately.
