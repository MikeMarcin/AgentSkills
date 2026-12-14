# Desktop applications

For Electron, Tauri or other embedded web shells, combine with [Web](web.md);
the shell still owns windowing, menus, shortcuts and OS integration.

## Layout and scrolling

- Preserve focus, selection and scroll position across resizes and pane
  reflows. Decide compaction (such as folding labels to icons) from measured
  width at layout time with one cross-platform rule, not guessed widths or
  per-platform thresholds.
- Route scrolling to the user's intent: a wheel over an empty or non-scrolling
  overlay scrolls beneath it, and a trackpad gesture stays with the nested
  scroller where it began. A scroller whose bar the OS hides still consumes
  gestures while it has non-zero scroll range.

## OS conventions and input

- Follow platform Command/Control, menu, chrome and dialog conventions without
  shadowing standard editing shortcuts. On macOS, `Option+letter` types
  characters and menus can intercept it before a text field does — avoid those
  shortcuts or yield to text input.
- Use toolkit command, settings, appearance and accessibility primitives rather
  than custom look-alikes. Distinguish hover, keyboard focus, selection and the
  active pane.

## Platform verification

- Run the actual shell or native app with each OS's real UI font. When the app
  can override the system theme, test it opposite the system theme and open
  menus and dialogs in that state.
- A browser preview of embedded content does not verify desktop window, menu or
  lifecycle behavior; state that limit explicitly.
