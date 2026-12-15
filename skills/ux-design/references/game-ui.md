# Game UI

For interfaces inside a game or real-time 3D experience (including mobile
games). Roblox experiences also read [Roblox](roblox.md); in-game debug tools
also read [Editors and tools](editors-and-tools.md).

## Play context, legibility and shops

- Classify each element as persistent HUD, contextual, world-space or menu,
  keeping the center of view clear. Guarantee readability independent of the
  scene behind it using backing plates, outlines or shadows that hold over
  bright sky, dark interiors and busy effects.
- Put alerts where the player is already looking. Scale feedback to
  significance: routine events stay quiet and important ones are unmistakable.
- Question identical titled panels around the screen edge. Drop a title when the
  reading identifies itself, and give each element a form that suits its
  meaning, such as a depth scale or a damage silhouette.
- During play, keep status text to what a glance takes in, such as a value and a
  word or two. Put full-sentence explanations in a contextual prompt, menu or
  log.
- In inventories, shops and upgrades, show effect, cost, already-owned state and
  comparison with the current item before commitment. Confirm irreversible
  spending, but where the platform supplies a purchase dialog, let that dialog
  be the confirmation (do not double-confirm).

## Displays, input switching and lifecycle

- Anchor to edges/centers and scale from a reference resolution across all
  supported aspect ratios (ultrawide, 4:3, portrait phones) within cutout and
  TV overscan safe areas; size room-distance text larger and provide UI/text
  scale where target displays vary.
- Follow the most recent input device dynamically: update glyphs, prompts and
  hit areas immediately on switch. For gamepads, ensure every control is
  reachable by directional navigation with visible highlight, set initial focus
  on menu open and restore focus on close. Keep touch controls clear of
  thumbstick/camera zones. Define explicitly which gameplay inputs an open menu
  or text field captures and enforce it consistently.
- In multiplayer, opening a menu does not pause the world — keep threats and
  time-critical state visible. Handle controller disconnect, suspend/resume and
  reconnection without losing menu context or unsaved choices.

## Performance, localization and accessibility

- Drive updates from game-state changes rather than per-frame rebuilds; minimize
  per-frame layout, text shaping and allocations, atlas icons, batch draws and
  profile frame time on the lowest supported hardware.
- Keep text out of baked images, route all player-facing strings through
  localization with room for expansion, verify font coverage (including RTL
  where shipped) and format numbers, currency and time per locale.
- Because game engines often lack an OS accessibility tree, provide explicit
  controls: subtitles with speaker names and sizing, color-independent cues,
  hold-vs-toggle options, remappable bindings, UI scale and settings to reduce
  camera shake, flashing and motion (avoiding rapid flashing by default).

## Game verification

- Playtest in the running game (not a static mockup) across bright, dark and
  busy scenes, switching input devices mid-flow and completing every menu with
  a gamepad alone where supported, plus safe-area/overscan and low-end frame
  time. One editor viewport capture does not verify other displays, input
  switching or performance.
