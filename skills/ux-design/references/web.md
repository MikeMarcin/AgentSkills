# Web interfaces

For desktop shells with embedded web content, combine with
[Desktop](desktop.md); for browser developer tools, combine with
[Editors and tools](editors-and-tools.md).

## Opening and visual direction

- Let the page's job set its opening. A public page leads with the subject's
  most characteristic image, statement, demonstration or interaction, drawn in
  SVG, type or CSS when no asset exists. An application opens on its primary
  task and current state.
- Let that opening element shape the page. Run it full width or build the
  headline into it, where the stock page sets a left headline beside an
  illustration. Give sections different forms when their content differs, such
  as a map, a week or a price list, where the stock page repeats hairline-ruled
  rows or identical rounded cards.
- Choose the background, headline face and accent for this subject. The usual
  fallbacks are cream with a serif headline and a coral or teal accent, and
  near-black with one bright accent. Gradient heroes, spaced capital labels
  above headings and a pill for every status come with them.
- A look that depends on a typeface installed on your machine disappears on
  others. Embed a licensed face the project already has, or design for the
  fallback font and check the page in it.
- For an expressive public page, a separate `frontend-design` skill, if the host
  has one, can add web-specific visual direction. This skill's interaction and
  verification rules still apply. Without it, work from this reference.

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
- Load the page cold. Where content depends on the clock or on interaction,
  check that the first view still works out of hours and before any click.
- Confirm dialogs trap focus while open and return focus to a useful control on
  dismissal. Inspect browser console and runtime errors, and report which
  browsers and viewports were exercised.
