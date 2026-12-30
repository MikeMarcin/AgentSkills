# Writing review questions (manifest version 3)

Give each independent decision a candidate in `{"schema_version":3,"candidates":[...]}`.
Use stable `id` and `revision`, a decision as the `title` and observable checks
as `criteria`. Use plain text. Show the subject directly in `now` and approved
material in `reference`. Skip narration of the screen and the page controls.

## Kinds

- `build` — Launch directly into the review scenario. Capture the Now image
  from that candidate. Confirm it stays open in the required fixture state.
  Record the launch check via successful preparation or `ready ID --evidence TEXT`.
  The helper displays `launch` for copying and never executes it.
- `design` — Show the actual options. Give openable artifacts a way to open.
- `decision` — Supply alternatives or the `document` to read.
- `audio` — One exact clip and purpose per question. Follow the
  [audio contract](audio-questions.md).

Use `why` for the reason, `steps` to exercise the feature, `links` for labelled
HTTP(S) destinations, `not_in_round` for exclusions and `note` for residual
context. Only include navigation when that is what the reviewer tests. Put
copyable input in the step's `value`. Keep IDs, revisions and file facts in
`metadata`. Reviewed text and media have no prose budget.

## Compare pictures of one view

Put before-and-after shots of a model, texture, shader or renderer change in
`compare`, not in `reference` and `now`. The page opens with a draggable line
between the first two pictures. The reviewer can also flip between them, see a
pixel difference and magnify one spot in every picture.

```json
{"compare": [{"url": "data:image/png;base64,…", "label": "Before"},
             {"url": "data:image/png;base64,…", "label": "After"},
             {"url": "data:image/png;base64,…", "label": "Blender render"}]}
```

- Give two to six pictures. Put the pair that decides the answer first. A
  reference render or a repeated capture is another entry.
- Capture every picture at one pixel size from one fixed camera. Pause animation
  and particles, fix random seeds and hide the interface.
- Use PNG. JPEG artefacts show up as differences.
- Put a picture with another framing in `reference`, `now` or `media`. If the
  camera or scene moved, recapture it: a comparison would mislead.
- Look at the comparison before sharing it. The page warns when a quarter of the
  picture changed, which usually means something moved.

## Rules

Run `check --manifest FILE`. Version 3 refuses unwaived violations on `init`.
Versions 1 and 2 report unchecked legacy format. For field shapes consult
[the format contract](session-contract.md#question-format-manifest-version-3).

| Rule ID | Limit or requirement |
|---|---|
| `title-words` | 12 words |
| `why-words` | One sentence, 25 words |
| `check-count` | 3 criteria |
| `check-words` | 20 words each |
| `step-count` | 5 steps |
| `step-words` | 20 words each |
| `not-in-round-count` | 3 exclusions |
| `not-in-round-words` | 15 words each |
| `note-words` | 60 words |
| `option-count` | 6 options |
| `option-words` | 15 words each |
| `image-label-words` | 12 words per label |
| `setup-note-words` | 40 words, mandatory |
| `waiver-reason-words` | 25 words, mandatory |
| `no-path-or-url` | Absolute paths and URLs belong in launch, links or copy values |
| `no-long-hex` | Keep hex strings of 12+ characters out of titles, why, criteria, steps and options |
| `no-tracker-id` | Keep tracker IDs out of titles, why and criteria. Standards like UTF-8 are allowed |
| `kind-required` | A supported kind, mandatory |
| `build-launch` | Launch on the question or its shared setup |
| `build-now-image` | Current image, or `compare` |
| `build-reference` | Approved images, `compare` or `"none"` |
| `design-image` | At least one image |
| `design-option-image` | One Now or compared image labelled with each `option` |
| `compare-size` | One pixel size for every compared picture, mandatory |
| `decision-material` | At least two options or a document |

### Waivers

The mandatory rules cannot be waived. Put a specific visible
reason in the question's `waivers` map. It binds the fingerprint.
For example, `{"build-now-image": "The change is a keyboard shortcut."}`.

### Shared setup

Define common instructions once under top-level `setups`. Each candidate's
`setup` names that entry. A question inherits the shared launch unless it
supplies its own. The page shows the shared note once per group.

```json
{"setups": {"local": {"launch": {"command": "python3 launch.py"}, "note": "Use the sample profile."}}}
```

## Examples

Run [`examples/question_kinds.py`](../examples/question_kinds.py) with
`--output NEW_DIR` for working examples of all four kinds, shared setup,
a waiver and a failing manifest. Replace synthetic media and verify the launch
command before using a template.

## Before you share the session

After check, initialization and preparation, open the page. Read the questions
in order. Verify each launch lands on the depicted surface and each copy
value works where the step says it does.

## Before and after

The rejected draft spent its opening on a commit, branch and tracker ID.
It described an import preview without showing it, then explained the review
buttons. Move provenance into metadata and show the approved and current views.

This 75-word revision passes `check`. Replace the placeholders with approved
option B and a capture from the frozen build. One step navigates to the
import dialog because this build cannot launch directly into it.

```json
{"schema_version": 3, "candidates": [{
  "id": "import-preview-b", "kind": "build", "revision": "workflow-import-v002",
  "title": "Is the import preview option B as approved?",
  "why": "You chose B; this is it built with the app's widgets.",
  "criteria": ["Opens with everything chosen and Import enabled.",
               "Updates show yours beside the file's, changes marked.",
               "The unknown action is named and refused."],
  "reference": [{"url": "data:image/png;base64,…", "label": "Option B as approved"}],
  "now": [{"url": "data:image/png;base64,…", "label": "Built preview with the sample file"}],
  "launch": {"command": "python3 /Users/reviewer/workflow-import-v002/launch.py"},
  "steps": [{"text": "In Settings, Agents, choose Import configuration… and paste this file.",
             "value": "/Users/reviewer/workflow-import-v002/look/synthetic-org.bpr-config.json"},
            {"text": "Try one choice per item, then Cancel."}],
  "not_in_round": ["The Profiles page and the settings move."],
  "metadata": {"rfc": "RFC-BPR-0112", "card": "BPR-2032", "frozen": "18a70bb96087", "built": "8af4a4501"}}]}
```

## Cue auditions

Use [this runnable manifest generator](../examples/cue_audition.py) for
competing sounds. One v3 `decision` per cue puts all the players together.
Match each audio label to an option, show its waveform and explain the
listening context. Ask for a single choice if required and reconcile
multiple selections. Reject all applies to that cue alone. Bind choices
to exact clip digests and revise the question whenever material changes.
A standalone clip uses `audio`. A `comparison_group` still takes separate
answers. Respect the six-option limit and the target's media budget.
