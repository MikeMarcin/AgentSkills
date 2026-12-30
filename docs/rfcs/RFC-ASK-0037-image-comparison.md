---
id: "RFC-ASK-0037"
title: "Compare pictures of the same view inside an attended review"
status: "Accepted"
---

# Compare pictures of the same view inside an attended review

Mandate (owner, 2026-12-29): "keep wipe as default, draft the RFC and implement it and
land it and push it and deploy it to the fleet as an update", followed by "being able to
zoom out the same spot view would be useful". This records acceptance of the behavior
below, which the owner tried as a standalone page before asking for it.

## Problem and grounded current behavior

Model, texture, shader and renderer changes are often small. A version 3 question shows
its pictures as [separate `reference` and `now` figures](../../skills/attended-review/assets/review.html)
in two columns, so a 1920-pixel capture appears at about a quarter of its size and the
reviewer compares from memory. The full-size viewer opens one picture at a time.
Reviewers have needed hand-made 4× crops to see one patch of shadow grain.

Two checks on existing captures shaped this proposal:

- Of nine before-and-after pairs in one consumer, three were aligned and changed 1–2.5%
  of their pixels noticeably. In the other six the camera, characters or interface had
  moved and 33–52% changed. No overlay can help those six.
- On a full-against-cheap shader question, the trial page found the known grain without
  prepared crops. Its counts matched an independent ImageMagick count on two crops.

The [hosted package](../../skills/attended-review/scripts/hosted_review.py) flattens every
picture into one captioned list, and the hub refuses unknown fields. A package is frozen
before it is first sent, so a hub that refuses it leaves that session unable to publish.

## Proposed behavior and boundaries

### Any pictures of one view

A version 3 question may carry `compare`, a list of two to six labelled inline images
(`url`, `label` and optionally the `option` it shows). There are no before, after or
ground-truth roles. A Blender render or a repeated capture is another entry. Every entry
has the same pixel size and shows the same view. A picture with other framing stays in
`reference`, `now` or `media`. The comparison binds the fingerprint like other material.

`check` refuses entries whose PNG or JPEG sizes differ, with no waiver. A comparison
satisfies the existing rules that ask for a Now image, a reference or an image for each
option, because its labels already say what is shown.

An older helper would show such a question without its pictures. A session holding one
requires a helper that knows the field, as earlier format additions did.

### The comparison view

The question opens on **Wipe** with the first two pictures and a draggable line. The
reviewer can choose any picture for either side and switch to:

- **Flip**, which swaps the two in place by click, Space or automatically.
- **Diff**, which colours changed pixels over a dimmed copy of the right-hand picture.
  The size of a change is the largest of its red, green and blue differences. Controls
  set how much to ignore (default 3 of 255) and how strongly to colour the rest.
  Zoomed out, each screen pixel shows the largest change beneath it, so a single
  changed pixel stays visible.

All modes share zoom and position. **Next difference** steps through the strongest changed
areas. **Same spot in every version** magnifies one patch from every picture side by side,
follows the pointer and can be zoomed in or out separately. The view can fill the window.
The page states how many pixels differ and warns when at least a quarter changed by more
than 12 of 255. It warns without refusing because a deliberate lighting change looks the
same to it. Refreshing the session keeps the reviewer's current mode, zoom and position.

The view works from the keyboard and by touch, including page scrolling past it on a
phone. It uses no network, dependency or server-side image processing. The comparison is
evidence for the reviewer. It never decides a verdict.

### Local pages and the hosted hub

One viewer source lives in this skill. The served page and the exported offline file
include it. AttendedReviewHub serves a checked copy of the same bytes.

A hosted package carries comparison pictures as references to its declared assets,
counted within the existing eight per item. Existing limits stay: static PNG, 4096 pixels
a side, 16 MiB decoded and 8 MiB a file, which excludes 4K captures. Packages without a
comparison are byte-for-byte what they were.

The hub advertises that it accepts comparisons. Before freezing a package that contains
one, the helper asks the selected hub and refuses with a clear message when it does not.
Nothing is frozen, so the session can still publish later. The hub is updated first.

### Capture guidance

The authoring guide tells agents to use a fixed camera, paused animation and hidden
interface, to prefer PNG, and to put anything unaligned outside the comparison.

### Deferred

- A map of whether each pixel moved closer to a reference render. Revisit with one real
  aligned set of before, after and render.
- Colouring known capture noise from a repeated shot. The reviewer can already compare
  the repeat by hand.
- Raising the hosted limits for 4K, and comparing video.

## Acceptance

- **RFC-ASK-0037-AC01** A question with two to six same-sized labelled pictures is
  admitted and bound by its fingerprint. Mismatched sizes, one picture and seven pictures
  are refused before anything is saved. An older session format is unchanged by reading it.
- **RFC-ASK-0037-AC02** In a real browser the live page and the offline file both open on
  Wipe with the first two pictures. The line, Flip, Diff, picture choice, zoom, pan and
  Next difference each change what is shown. A refresh keeps the current view.
- **RFC-ASK-0037-AC03** The reported counts equal an independent count for a known pair.
  One changed pixel remains visible in a zoomed-out Diff of a 4K picture, and identical
  pictures report no difference.
- **RFC-ASK-0037-AC04** The same-spot view shows the same patch from every picture and
  zooms in and out without moving the main view.
- **RFC-ASK-0037-AC05** A comparison published to a hub that supports it renders the same
  view there and returns its verdict to the origin. Against a hub without support,
  publication stops with nothing frozen, and a package without a comparison is unchanged.
- **RFC-ASK-0037-AC06** The hub's viewer bytes match this skill's, and a check fails when
  they differ.

## Delivery

[ASK-0229](../issues/30-in-progress/ASK-0229-image-comparison.md) builds the format, viewer and
publisher. [ASK-0230](../issues/10-backlog/ASK-0230-close-image-comparison.md) closes out.
AttendedReviewHub owns the hub side as ARH-0016 on its own board.
