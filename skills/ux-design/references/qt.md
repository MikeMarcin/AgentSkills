# Qt applications

Combine with [Desktop](desktop.md), and [Editors and tools](editors-and-tools.md)
for developer tools. Keep the module the project uses and check its Qt version
before relying on newer APIs.

## Layout, palettes and platform styles

- Use layouts, stretch factors and size policies instead of fixed geometry. A
  scroll area or wrapping text view (notably `QPlainTextEdit`) can keep a few
  pixels of horizontal range while wrapping; verify the range is zero, not just
  that the scrollbar is hidden.
- Separate form sections with spacing and a heading before putting a `QGroupBox`
  around each one.
- Prefer `QPalette` roles and platform styles over Qt Style Sheets (QSS): QSS
  replaces native drawing piecemeal, so styling one widget often breaks related
  subcontrols, focus or dark mode. Follow project QSS restrictions. On Qt 6.5+,
  track `QStyleHints::colorScheme`.
- Menus, dialogs and popups are separate windows — a subtree palette does not
  reach them. Apply the theme application-wide or through one central popup
  hook, and test with the app theme opposite the OS theme. Check rarely tuned
  palette pairs (such as `Mid` under `Base` text) and fixed-color style
  indicators that vanish in dark mode.
- Account for platform geometry quirks: on macOS, flat `QPushButton` and
  auto-raise `QToolButton` outside a toolbar still draw native bezels, and push
  buttons lay out by bezel unless `Qt::WA_LayoutUsesWidgetRect` is set; Windows
  11 adds label padding. Paint cross-platform secondary buttons from palette
  roles and measure each painted face.
- Share commands via `QAction` and `QKeySequence::StandardKey`, wrap visible
  text in `tr()`/`qsTr()`, and on macOS manage any parentless `QMenuBar` so it
  keeps working after the last window closes.

## Data, fonts and threading

- Use `QAbstractItemModel` views for large or changing data, emitting
  fine-grained change signals instead of model resets so selection, expansion
  and scroll survive. Construct hidden alternative views lazily to avoid
  stalling the GUI thread. Touch widgets only from the GUI thread.
- Qt sends no font-change event when assigned a font equal to the current one —
  recompute derived metrics (such as tab width) explicitly. `QPlainTextEdit`
  ignores line height; leave that setting visibly unavailable rather than
  faking it.

## Accessibility and focus

- Give every focusable widget a unique accessible name and enforce uniqueness
  with a test, because duplicates recur. Remove widgets from the accessibility
  tree when assistive technology should not reach them (hiding alone can leave
  them reachable).
- Qt hides tooltips on focus changes: post focus-triggered tooltips to the next
  event-loop turn, and anchor tooltips for small marks directly beside them.

## Qt verification

- Exercise flows with `QTest` where available. `QT_QPA_PLATFORM=offscreen` uses
  a fallback style, light palette and substitute fonts (~2× wider than native
  UI fonts), so layouts can pass offscreen and fail natively or vice versa.
  Judge visuals from natively drawn windows (on macOS, native platform with
  `Qt::WA_DontShowOnScreen` captures native drawing off-screen).
- `QT_SCALE_FACTOR` multiplies the device pixel ratio rather than replacing it.
  A never-activated window paints with the inactive palette, and programmatic
  clicks leave focus rings — activate the window and clear stray focus before
  capture. Check 100%, 125% and 200% scaling, narrowest panel widths, light/dark
  schemes and a larger system font on each target OS.
