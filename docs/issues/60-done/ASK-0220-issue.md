---
schema: "implement-rfc.card.v1"
id: "ASK-0220"
title: "Move the shared tooling out of implement-rfc into spec-toolkit-core"
status: "Done"
rfcs: []
depends_on: []
metadata: {"filing_id":"90b84443-9f4d-4e53-89f9-7334d47053a5","origin":"Owner request, 2026-12-27","draft_sha256":"28c5944ed4f4b39a27d0148aadea8919c9b4d917e41cb74734457c5f02c8f5d7"}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"c1e600590b2f9ce5db1acad5835ff4747528b0eb","evidence":{"kind":"observation","detail":"25 modules and 3 schemas live in spec-toolkit-core. They load with nothing else present. The check, now part of the test driver, finds an edited copy and any import of implement-rfc's own modules."}},{"criterion":"AC02","outcome":"pass","revision":"c1e600590b2f9ce5db1acad5835ff4747528b0eb","evidence":{"kind":"observation","detail":"The packaged skills/implement-rfc tree is 8b385c10, the same Git tree as 784c2021, which was installed and verified on macOS, Linux and Windows. All 57 of its test modules pass, and the RFC bundle and standalone import checks pass with MASK in temporary folders."}},{"criterion":"AC03","outcome":"pass","revision":"c1e600590b2f9ce5db1acad5835ff4747528b0eb","evidence":{"kind":"observation","detail":"Nothing an existing project has installed changes, so there is no upgrade to resume from. The bundle check's combined upgrade passes."}},{"criterion":"AC04","outcome":"pass","revision":"c1e600590b2f9ce5db1acad5835ff4747528b0eb","evidence":{"kind":"observation","detail":"All 90 board tests pass against the library, including the comparisons of command output with and without the service. This card's own claim and finish ran on an enrolled project."}},{"criterion":"AC05","outcome":"pass","revision":"c1e600590b2f9ce5db1acad5835ff4747528b0eb","evidence":{"kind":"observation","detail":"CONTRIBUTING.md, AGENTS.md, the board service README and a new library README say where to edit the code and why a copy is packaged. The installed skill documents describe the installed paths, which did not change."}}]
---

# Move the shared tooling out of implement-rfc into spec-toolkit-core

[CONTRIBUTING.md](../../../CONTRIBUTING.md#shared-specification-tooling) names
`spec-toolkit-core` as the shared library behind authoring and implementation, and gives it
schemas, validation, project discovery, tracker operations, continuation and evidence
handling. That code still ships inside `implement-rfc`, and the shadow board's client was
added there too. The owner expected to find it in the library.

The owner asked for the move at once, accepting that a changed board client would restart
the shadow window of ASK-0217. The decision below avoids that.

## Scope

- List which scripts are shared and which belong only to implementing an RFC. The board
  client (`board_client.py`, `board_git.py`, `board_shadow.py`) goes with tracker operations.
- Decide how the library reaches a machine. MASK installs flat bundles and individual
  skills, so an individual skill may arrive without its library. If this needs a MASK
  change, record it as separate work there.
- Move the shared code once, and keep one place to edit it.
- The library has no user command. `.mask/skill-config/implement-rfc/`, the existing schema
  IDs and the private board settings stay where they are.

Upgrading any project or machine is not part of this card.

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
