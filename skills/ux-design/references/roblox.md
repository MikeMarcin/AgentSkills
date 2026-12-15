# Roblox experiences

Combine with [Game UI](game-ui.md). Studio plugins use
[Studio plugins](roblox-studio-plugins.md) instead. Check current Roblox
Creator docs when exact API behavior matters.

## Structure, layout and text

- Keep UI source where the project's sync tool expects it (`ScreenGui`,
  `SurfaceGui`, `BillboardGui`). Set `ResetOnSpawn` deliberately: its default
  rebuilds UI on respawn and discards state.
- Combine `UDim2` Scale and Offset with `UISizeConstraint`,
  `UIAspectRatioConstraint` or viewport-driven `UIScale` (pure Scale blows up
  on tablets and cramps phones). Use `AnchorPoint`, `UIListLayout`,
  `UIGridLayout`, `UIFlexItem`, `UIPadding`, `AutomaticSize`, `ZIndex` and
  `DisplayOrder`.
- Reflow panels for small viewports instead of shrinking one fixed desktop
  layout with `UIScale`: at half scale, 20 px text renders at 10 px. Set a floor
  for the rendered text size.
- Question the genre's stock look: a `FredokaOne` heading on a rounded board, a
  coin pill and bouncing tweens. Keep controls where players expect them, such
  as close at the top right, and take type, shape and material from the
  experience.
- Respect Roblox chrome via `ScreenGui.ScreenInsets`: default
  `CoreUISafeInsets` clears the top bar and cutouts; reserve `DeviceSafeInsets`
  or `None` for full-bleed backgrounds; use `TopbarSafeInsets` or
  `GuiService.TopbarInset` for top-bar UI. Replace core UI (chat, backpack,
  player list) only when the experience implements that function.
- Prefer explicit `TextSize` + `AutomaticSize`/wrapping over `TextScaled`
  (which yields inconsistent sizes across devices; if used, bound it with
  `UITextSizeConstraint`). Honor `GuiService.PreferredTextSize` and measure with
  `TextService:GetTextBoundsAsync`. **Always escape user-provided text inside
  `RichText`.**
- Use nine-slice (`ScaleType.Slice`/`SliceCenter`), `UICorner`/`UIStroke`/
  `UIGradient` and sprite sheets (`ImageRectOffset`/`ImageRectSize`). Reserve
  `CanvasGroup` for genuine group transparency — it costs texture memory and
  resolution.

## Input and platform services

- Adapt to `UserInputService.PreferredInput` and its change signal (a newly
  connected gamepad may not register until used). Never infer device type from
  screen size or `TouchEnabled` alone.
- Bind buttons with `GuiButton.Activated` (mouse, touch and gamepad). For
  gamepads, set/restore `GuiService.SelectedObject`, configure `Selectable`,
  `NextSelection*`, `SelectionImageObject` and `SelectionGroup` with
  `SelectionBehavior* = Stop` to trap dialog focus, and bind Back to close.
  Use `ContextActionService` or `ProximityPrompt` where device-aware prompts
  fit.
- Filter all player-to-player text with `TextService:FilterStringAsync` (using
  the audience-specific result method) and allow for long/non-Latin display
  names.
- Start purchases via `MarketplaceService` prompts (Robux price, owned state,
  no extra confirm), disclose odds before paid random items and check
  `PolicyService:GetPolicyInfoForPlayerAsync` for regional restrictions.
- Use `LocalizationService` tables with explicit `AutoLocalize` on dynamic
  text. When `GuiService.ReducedMotionEnabled` is true, replace movement tweens
  with fades or instant changes.

## Studio verification

- Playtest in Studio with the Device Emulator (phone, tablet, desktop, console,
  orientations, safe insets, top bar), gamepad-only navigation, larger text and
  reduced motion. Run multi-client tests for replicated state, inspect Output
  for errors and check MicroProfiler on heavy frames.
- Report emulated profiles separately from real devices — emulation does not
  verify touch feel, device performance or console readability.
