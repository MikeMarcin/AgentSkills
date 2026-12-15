# Mobile applications

For native or cross-platform phone and tablet apps. Mobile web uses
[Web](web.md); phone and tablet games use [Game UI](game-ui.md).

## Touch, text and keyboard

- Follow iOS and Android navigation, back, sheet and system-control conventions
  independently even under a shared visual identity.
- Question a gradient hero card above a stack of rounded cards. Use platform
  lists and sections for repeated rows, and let one element carry the emphasis.
- Keep primary actions within reachable thumb zones clear of safe areas, system
  bars and display cutouts. Meet platform touch-target minimums (at least 44 pt
  on iOS / 48 dp on Android), expanding hit areas beyond small icons when
  needed.
- Use platform text styles and accessibility semantics so Dynamic Type / font
  scaling and screen readers work; avoid fixed-height text containers that clip
  enlarged or translated text.
- Match keyboard type and focus movement to each field, and keep the focused
  field, validation message and submit action visible above the software
  keyboard.

## Lifecycle and native verification

- Preserve drafts and navigation context across interrupted requests,
  connectivity loss, permission denial and background/foreground transitions,
  offering retry or recovery at the failure point.
- Exercise the app in an available simulator or device (compact phone, tablet
  or rotation if supported, enlarged text, keyboard overlap, back navigation
  and screen-reader order). A browser preview or shared-framework build alone
  does not verify native interaction or accessibility.
