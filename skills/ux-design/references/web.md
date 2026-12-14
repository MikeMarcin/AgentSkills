# Web interfaces

For desktop shells with embedded web content, combine with
[Desktop](desktop.md); for browser developer tools, combine with
[Editors and tools](editors-and-tools.md).

## Layout, styling and delivery

- Preserve deep links, browser Back/Forward and semantic landmarks; give wide
  tables and canvases an explicit small-screen treatment rather than page
  overflow. Anchor and in-page jumps must land with the whole target visible
  below any sticky header.
- Keep CSS specificity predictable with one clear owner for each component's
  spacing and layout; inspect competing rules when a utility or component style
  silently cancels another.
- Keep external fonts and third-party assets within the project's network,
  privacy and offline constraints; supply fallback metrics and reserved media
  dimensions to avoid layout shifts.
- A generated HTML file opened from disk (`file://`, such as a report or review
  page) must inline its styles, scripts, fonts and images — or degrade to
  readable content without them — and remain usable without a server unless the
  producing tool serves it.

## Browser verification

- Test narrow and wide viewports plus the exact breakpoint where layout changes,
  touch paths without hover, and browser zoom.
- Confirm dialogs trap focus while open and return focus to a useful control on
  dismissal. Inspect browser console and runtime errors, and report which
  browsers and viewports were exercised.
