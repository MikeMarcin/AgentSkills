# Editors and tools

Combine with the applicable toolkit reference: [Qt](qt.md) or
[Desktop](desktop.md), [Web](web.md), [Immediate mode](immediate-mode.md) or
[Roblox Studio plugins](roblox-studio-plugins.md).

## Workspace, modes and input

- Build visual character from precise hierarchy and alignment. Reserve color for
  semantic state (selection, active object, modified, warning, error, running).
- Question the stock editor look: dark panels with one bright accent, a spaced
  capital label over every field, a box around every group and a colored badge
  on every row. Plain labels, weight and alignment do the same work in less
  space.
- Persist per-user panel/dock layout with a reset-to-default command, keeping
  unrelated panels stable when toggling one.
- Distinguish **modes** (in-place scene/world state) from **documents** (own
  canvas). Change modes only through an explicit mode control, never as a side
  effect of dock visibility, tab switch or focus. Make active tool, recording,
  read-only and play-mode states unmistakable — edits that will be discarded
  (such as during Play) must look visually distinct.
- Synchronize selection and active object across viewport, hierarchy and
  inspector. On multi-selection, show mixed values explicitly and leave them
  untouched until edited.
- Route input by capture: while a viewport captures the pointer for navigation,
  suppress editor shortcuts; send pointer events to what is under the pointer
  without waiting for keyboard focus. Scope remaining shortcuts to the focused
  panel, avoid host-owned shortcuts and support rebinding where the host does.
- Keep previous/next navigation controls for changes, results or problems
  enabled and stopping at each end without wrapping or crossing files. Pin logs
  and transcripts to new output only while already scrolled to the bottom; keep
  items awaiting input beside the control that answers them.

## Editing, data safety and agents

- Coalesce each user-meaningful change (drag, slider scrub, multi-field commit)
  into one undo step. Unsaved means content differs from the last save — undoing
  back to saved clears the dirty marker, discard restores exact saved bytes,
  and unsaved work survives crashes. Provide snapping with visible state plus a
  bypass modifier, numeric entry and explicit units.
- Report validation errors at the field and affected hierarchy object with log
  links back to the source. Warn and proceed on recoverable content errors
  rather than blocking the workflow.
- For edit-to-run loops, run exactly what is on screen (unsaved edits included)
  without a manual export/cook step, and surface the runtime's own startup
  failure reason.
- When agents edit alongside humans, route both through the same edit and undo
  service, preserve locks and newer human edits, and never substitute agent
  confidence for visual acceptance.
- Virtualize long lists/trees with incremental filtering, stable sorting and
  preserved selection/scroll across refreshes; show last-updated time and
  in-progress status for live/polled data.
- In tables, right-align numbers and their headings with consistent units and
  precision. Decide which columns shrink, wrap or hide as the panel narrows, and
  keep the column that identifies the row readable.

## Viewports and code views

- Draw manipulation handles at fixed on-screen size scaled by device pixel
  ratio, above scene geometry, with an outline legible over any background.
  Move handles with live preview and commit on the pointer event (not a timer).
  Hit-test against the drawn frame; while a new frame is pending, keep the last
  image and pause picking with a visible reason.
- Match preview tone mapping and lighting to shipped output, frame content on
  open and show an intentional empty state rather than a renderer placeholder.
- In code and diff views, draw selection solidly above change fills while
  keeping syntax colors above the contrast floor.

## Tool verification

- Run against scale-revealing data (thousands of objects, long paths/names,
  deep hierarchies, large files) and exercise select → edit → undo-back-to-saved
  → redo → save → close → reopen, multi-select mixed values, mode transitions,
  edit-to-run, cancelled long operations and dock reset. Report builds and
  datasets used.
