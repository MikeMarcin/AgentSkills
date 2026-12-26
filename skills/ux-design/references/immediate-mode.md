# Immediate-mode UI

Combine with [Editors and tools](editors-and-tools.md). Check the library
version the project pins first, because font, docking and input APIs change
between releases.

## Identity, undo and theming

- Derive widget IDs from stable object identifiers, never list indices or
  mutable labels; use `PushID` or `##` suffixes so duplicate labels keep
  independent state.
- Treat the UI pass as a stateless view over the application model. Commit
  undoable changes on edit end (e.g., `IsItemDeactivatedAfterEdit`) so a drag
  or text edit becomes one undo step, keeping live preview separate where
  needed.
- Centralize style metrics and semantic colors in one theme function; scattered
  per-widget style pushes drift and leak when a pop is missed.
- Use `CollapsingHeader` for sections people actually close. Separate short,
  always-visible groups with spacing or `SeparatorText`.
- Give secondary text its own theme color. `TextDisabled` on live values or
  instructions makes them look unavailable.
- Rebuild or scale font atlases natively for display DPI (100% and 200%) —
  scaling up a low-DPI atlas blurs text.

## Layout, overlays and help

- `SameLine` never wraps, and default input widths follow the window width, so
  a row of filters can run past the right edge. Set item widths and start a new
  line when the next item does not fit the remaining width.
- Tables that neither scroll sideways nor sit in an auto-resizing window default
  to equal-width columns, which truncate names while numbers sit in empty space.
  Fit short columns to their contents and stretch the main text column.
- No column flag right-aligns text. Move the cursor before drawing the cell or
  calling `TableHeader`. Reserve space for the sort arrow and any sort-order
  number, or an auto-fit column can grow every frame.
- Over a running game, place the overlay clear of the game's own HUD and give
  text a nearly opaque backing. Set that with `SetNextWindowBgAlpha`;
  `style.Alpha` fades the text too. Check it over bright and busy scenes.
- Plain text such as a `TextDisabled("(?)")` marker cannot take keyboard or
  gamepad focus. Call `SetItemTooltip` immediately after the control it
  explains, or after a focusable help marker such as `SmallButton`, so help
  appears on hover and navigation focus.

## Input capture and frame cost

- Read capture flags (`WantCaptureKeyboard`, `WantCaptureMouse`) every frame so
  the host withholds game/viewport input while the UI owns it and clicks reach
  the UI without waiting for focus.
- Because the entire UI rebuilds every frame, clip long lists with the
  library's clipper, avoid string formatting and heap allocations in hot loops
  and profile tool panels inside the host application.
- Verify ID uniqueness on duplicate objects, drag/text undo granularity, DPI
  crispness, input capture handoff and frame time at realistic data scale.
- To capture screenshots without opening a host window or taking focus, run a
  context with no platform backend: set `DisplaySize` and `DeltaTime`, supply
  the font texture the way the pinned version expects, run several frames so
  auto-sized windows and tables settle, then render `ImDrawData` offscreen.
  This does not cover input capture or legibility over the real game.
