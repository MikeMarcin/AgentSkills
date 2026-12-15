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

## Input capture and frame cost

- Read capture flags (`WantCaptureKeyboard`, `WantCaptureMouse`) every frame so
  the host withholds game/viewport input while the UI owns it and clicks reach
  the UI without waiting for focus.
- Because the entire UI rebuilds every frame, clip long lists with the
  library's clipper, avoid string formatting and heap allocations in hot loops
  and profile tool panels inside the host application.
- Verify ID uniqueness on duplicate objects, drag/text undo granularity, DPI
  crispness, input capture handoff and frame time at realistic data scale.
