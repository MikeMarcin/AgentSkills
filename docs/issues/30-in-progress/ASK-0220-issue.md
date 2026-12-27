---
schema: "implement-rfc.card.v1"
id: "ASK-0220"
title: "Move the shared tooling out of implement-rfc into spec-toolkit-core"
status: "In Progress"
rfcs: []
depends_on: []
metadata: {"filing_id":"90b84443-9f4d-4e53-89f9-7334d47053a5","origin":"Owner request, 2026-12-27","draft_sha256":"28c5944ed4f4b39a27d0148aadea8919c9b4d917e41cb74734457c5f02c8f5d7"}
---

# Move the shared tooling out of implement-rfc into spec-toolkit-core

[CONTRIBUTING.md](../../../CONTRIBUTING.md#shared-specification-tooling) names
`spec-toolkit-core` as the shared library behind authoring and implementation, and gives it
schemas, validation, project discovery, tracker operations, continuation and evidence
handling. That code still ships inside `implement-rfc`, and the shadow board's client was
added there too. The owner expected to find it in the library.

Moving the board client changes what the machines run, so the shadow window of ASK-0217
restarts when they have the new version. The owner chose this while the window was new.

## Scope

- List which scripts are shared and which belong only to implementing an RFC. The board
  client (`board_client.py`, `board_git.py`, `board_shadow.py`) goes with tracker operations.
- Decide how the library reaches a machine. MASK installs flat bundles and individual
  skills, so an individual skill may arrive without its library. If this needs a MASK
  change, record it as separate work there.
- Move the shared code once, and keep one place to edit it.
- The library has no user command. `.mask/skill-config/implement-rfc/`, the existing schema
  IDs and the private board settings stay where they are.

The machines and projects already in the shadow window are upgraded as part of ASK-0217.
Other projects need their own approval.

## Decision, 2026-12-27

MASK installs each skill from its own store folder and has no dependencies between skills,
so a machine with only `implement-rfc` could not find a separate library. As the animation
skills already do, the source lives in `spec-toolkit-core/` and `implement-rfc` carries a
generated copy that a check compares. This changes AC01, which first asked for no copy.
The installed files stay byte for byte the same, so nothing needs an upgrade and the shadow
window does not restart. A package of its own needs dependencies in MASK first.

## Acceptance

- AC01. The shared code lives in `spec-toolkit-core`, and the authoring and implementation
  skills use it from there. The copy in `implement-rfc` is generated, and a check fails if
  it differs.
- AC02. A standalone `implement-rfc` install on a clean machine can still run its scripts,
  on macOS, Linux and Windows.
- AC03. An existing project upgrades and resumes with its original settings, claims and
  plans.
- AC04. The board commands behave the same before and after the move, including on a project
  enrolled with the board service. No waiting receipt is lost.
- AC05. CONTRIBUTING.md, the skill documents and the board service's README describe where
  the code is now.
