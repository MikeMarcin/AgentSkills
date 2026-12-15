---
name: ux-design
description: Design, implement, restyle or critique user interfaces (UI), their visual design and interaction flows for web, mobile, desktop, Qt, Roblox, games, Dear ImGui, editors and developer tools.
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

## Set the visual direction

For a local fix, match the surrounding surface and skip this section. An
explicit request, brand or design system outranks everything here.

Decide how much identity the surface should have:

- **Its own:** public pages, game menus and launch screens. Take type, color and
  imagery from the subject's materials, places and vocabulary. Give the first
  view one large element that only this subject could have, keep the rest quiet
  around it and keep artwork off essential text.
- **Restrained:** applications, editors, inspectors and settings. Character
  comes from alignment, density and consistent type. Keep color for state and
  the primary action.
- **Borrowed:** plugins, system panels and embedded tools. Use the host's type,
  palette and controls.

Before building a new surface, name the design you would give any similar brief,
then change each part that has no reason in this one. The references name stock
looks for their surfaces. Replace a stock choice with one drawn from the subject
or task rather than only deleting it. Keep a familiar choice when you can say
what it does here.

- Make every box, divider, badge, icon, number and heading show grouping, order
  or state. Try spacing and alignment before adding a container, and leave
  clearly more space between groups than inside them.
- Build hierarchy from a few type sizes, then weight and color. Use tabular
  figures for numbers that change or get compared.
- Use motion to show what an action changed. Motion nobody triggered needs a
  purpose, such as a warning during play.

## Compose with real content

For substantial work, describe the layout and key interaction briefly. Match
approved mockup measurements. Use real objects, long realistic labels, counts
and translated strings; identify sample data honestly.

Choose one clear primary emphasis per task, inspect icons at actual size and
check rendered contrast — including text over highlights at fractional scale.
Reinforce status colors with labels or shapes. Preserve text scaling and reduced
motion.

Name each action by its result in the user's vocabulary and keep that name
through progress, confirmation and undo. Errors say what failed and what to do
next. Empty states offer the first useful action.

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
captures.

Then judge the capture as a composition. Check what reads first, whether related
items look related and what could go without losing meaning, and remove it. Fix
observed issues and recheck.

Show rendered changes with screenshots. Report exercised interactions, code
checks and unavailable runtime, device or input coverage separately.
