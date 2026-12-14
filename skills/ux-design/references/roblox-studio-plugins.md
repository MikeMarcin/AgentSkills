# Roblox Studio plugins

Combine with [Editors and tools](editors-and-tools.md); do not load
[Roblox experiences](roblox.md). Check current Roblox Creator docs when exact
plugin API behavior matters.

## Studio integration and theming

- Host persistent panels in a `DockWidgetPluginGui` (`DockWidgetPluginGuiInfo`),
  using standard Roblox UI layout primitives (`UIListLayout`, `AutomaticSize`,
  `GuiButton.Activated`). Trigger commands from a toolbar button, register
  frequent actions with `plugin:CreatePluginAction` for user-bindable shortcuts,
  and track Studio's `Selection` service so the plugin follows Explorer and
  viewport picks.
- Read theme colors from
  `settings().Studio.Theme:GetColor(Enum.StudioStyleGuideColor...)` and restyle
  on `settings().Studio.ThemeChanged`. Persist user settings via
  `plugin:SetSetting` / `plugin:GetSetting`.

## Undo recordings

- Wrap each user-meaningful edit in `ChangeHistoryService:TryBeginRecording` /
  `FinishRecording` with a clear Undo action name. Only **one** recording per
  plugin can be open at once (`nil` means a prior recording was left open), and
  **reloading a plugin does not cancel an open recording** — store the
  recording ID so a reload can cancel it cleanly.

## Studio verification

- Test in Studio against large hierarchies, long names and multi-selection:
  docking/undocking, both Studio themes, Undo/Redo of every edit and Play mode
  (where edits to the running session are discarded).
