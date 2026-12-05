---
id: "RFC-ASK-0023"
title: "One shared acquire-audio skill for AITO and Athens"
status: "Implementing"
---

# One shared acquire-audio skill for AITO and Athens

Imported from [RFC-DRAFT-0004](drafts/RFC-DRAFT-0004-acquire-audio.md) after a
critical review on 2026-12-05; the owner directed implementation the same day.
Work and closeout: [ASK-0149](../issues/30-in-progress/ASK-0149-shared-acquire-audio.md).

## Problem and grounded current behavior

Two consumers carry diverging copies of one workflow:

- **AITO** tracks a real directory `.agents/skills/acquire-audio/` (`SKILL.md`,
  `references/aito.md`, `agents/openai.yaml`) and a hand-maintained
  `.claude/skills/acquire-audio/SKILL.md` shim; its `.gitignore` lists MASK links
  one skill at a time and has no entry for this one. The skill searches a synced
  catalog without opening a source or needing the library mount, opens only
  shortlisted originals through an operator-supplied mount, and has the agent
  write a per-selection script whose `--verify` reopens the catalog, rehashes,
  fully decodes and compares a frozen manifest. Auditions go to a product folder
  inside the repository; admission, cook and runtime binding belong to other
  owners. `references/aito.md` holds only product, tooling and owner-machine
  facts.
- **Athens** retains a draft package under
  `docs/rfcs/assets/athens-audio-pass/proposed-skill/acquire-audio/` for
  RFC-ATH-0020 (Proposed), whose card ATH-0069 asks for a repository-owned
  install. It allows a bounded pack listing when no catalog exists, requires two
  positive rights answers (repository retention, platform hosting) before
  adoption, keeps previews and rejected bytes in operator scratch, commits the
  adopted original and distinct heard delivery to Git LFS with a per-cue receipt,
  binds a Roblox asset ID only after an authorized import, and ships
  `scripts/selection.py` (`measure`, `render`, `verify`). The helper hardcodes
  `audio/` paths, a `roblox_host` rights field and the Roblox import profile.
  Athens's only committed record, `audio/records/2026-11-28-approved-cues.json`,
  is an aggregate of multi-layer edits with cue-named renders; the draft receipt
  contract cannot express or verify it.

Shared core: a cue sheet, library-first search, frozen digest and measurement
evidence, at most A/B static-gain auditions, verdicts bound to exact digests, and
versioned replacements. Search basis, audition location, retention, delivery
platform and tooling differ and are consumer choices.

AgentSkills is a public repository. It keeps consumer facts in
`<consumer>/.mask/skill-config/<id>/project.md` (clang-split-refactor,
concept-art-approval-pipeline) and discloses platform guidance in branch
references (ux-design and concept-art `references/roblox.md`). Its test driver
`scripts/run_tests.py` lists each package's tests explicitly.

## Proposed behavior and boundaries

**Shared package.** Add `skills/acquire-audio/` with `SKILL.md`,
`agents/openai.yaml`, the original-contribution `LICENSE`, branch references, one
stdlib helper and its tests; register it in `mask-source.json`, the README
catalog, `scripts/run_tests.py` and the provenance record, which names both
consumer drafts as the owner's own adapted sources. It follows
writing-for-agents: steps every run needs stay in `SKILL.md`; each reference is
reached by a pointer naming its branch — `references/rights.md` before qualifying
a recording, `references/repository-retention.md` in that retention mode,
`references/roblox.md` before preparing or binding a Roblox delivery.

**Privacy boundary.** Nothing this work adds to AgentSkills — package, tests,
tracker cards, closeout or provenance — states a consumer's products, tools,
library holdings, providers, rights records, storage locations, accounts or
native paths. The two consumer repository names may appear outside the package
only. Generic licence and platform rules may appear in the package.

**Procedure.** Read the project context; write the cue sheet; search
library-first; qualify rights per exact recording; freeze evidence; audition;
record the verdict; adopt under the retention mode; bind a platform asset when
one is declared; report. Rules the merge must keep, where the sources differ:

- *Search.* Catalog search reads verified local snapshots and needs no mount;
  with no catalog, a provider and pack named for the cue permit a bounded
  listing. A gap is recorded. An unindexed pack or external page is a separately
  labelled source with its own licence evidence; acquiring a provider or
  accepting terms is the operator's attended act.
- *Rights.* Nothing is copied into a repository, shared with reviewers or
  uploaded before that audience and use are evidenced for the exact recording.
  An unknown or denied grant blocks those bytes and the agent offers a keepable
  alternative. No recording goes to a transcription, caption, embedding or
  training service unless its rights record allows it.
- *Evidence.* Short transients below the loudness gate are recorded as
  unmeasurable with peak, duration and listening evidence. Loops record frame
  boundaries and are heard across at least three wraps.
- *Audition.* The project context names the listening location and whether it is
  committed. A verdict covers only the digests heard; a changed file or source is
  a new version. A review session is handed to `attended-review`.
- *Scope.* Admission, cook, runtime binding and uploads stay with the owners the
  project context names. New music generation is outside the skill.

**Retention modes.** The project context selects one.
*External originals* (AITO): originals stay in the library; the agent writes the
per-selection script described above, and its `--verify` passing on a fresh run
completes the freeze. The shared helper's `measure` may supply measurements; no
shared manifest format is defined.
*Repository retention* (Athens): the adopted original and distinct heard delivery
are committed as LFS objects with the Athens draft's rights note and per-cue
receipt, verified by the helper. Catalogs and unqualified bytes stay out of
repositories in both.

**Helper.** `scripts/audio_selection.py` adapts Athens's `selection.py`.
`measure` and `render` keep their behavior, including the `pcm16-v1` recipe
bounds. `verify` changes in three ways: `--media-root` (default `audio`) replaces
the hardcoded root, with the `sources`, `renders`, `records` and `rights`
subfolders fixed beneath it; the rights field `roblox_host` becomes
`platform_host`; and a required receipt field `platform` (`"roblox"` or `null`)
selects the checks, so a caller cannot skip a gate by omitting a flag. With
`"roblox"`, `platform_host` must be `allowed` and the delivery must meet the
import profile RFC-ATH-0020 recorded on 2026-11-28: one audio track in MP3, OGG,
WAV or FLAC, at most 48 kHz, mono, stereo, 3.0 or 5.1, under 20,000,000 bytes and
under 420 seconds. With `null`, neither applies. Tests are offline against a
disposable Git fixture whose pointer blobs are written directly; media tests run
only when FFmpeg is present.

**Project context and machine facts.** The skill reads
`<consumer>/.mask/skill-config/acquire-audio/project.md` and resolves its paths
against the consumer: libraries and providers by logical name, rights records,
catalog tooling, retention mode and media root, listening location, platform,
owners, precedents and verification commands. Without it the agent inventories
the consumer and asks for the library and rights facts before searching. This
RFC defines no machine-level settings file. A mount root or catalog cache is
either written in the project context, where that consumer's own rules permit a
native path, or supplied by the operator at run time. Evidence records carry
library-relative locators only.

**Order and authority.** (1) Commit the package and pass AgentSkills checks.
(2) Push AgentSkills `main`, which the owner authorized on 2026-12-05 after
verification; only commits are pushed and unrelated uncommitted work stays
local. (3) Set up each consumer with `mask install acquire-audio` previewed by
`--dry-run --json` and approved by plan hash. Consumer changes are committed
locally with explicit paths; no consumer is pushed.

- *AITO.* Before installing, and in one commit: move every `references/aito.md`
  fact into the project context, `git rm` the tracked skill directory and shim
  (Git history retains them) and add both link paths to `.gitignore`. If the
  install preview still reports a collision or a replacement of an unmanaged
  path, stop and report.
- *Athens.* Write the project context from RFC-ATH-0020 and the draft
  references, name the retained draft package as superseded provenance, and
  install. Athens's tracker and draft package are not edited; the final report
  lists the RFC-ATH-0020 and ATH-0069 statements the shared install contradicts
  (repository-local package, dependencies resolving within Athens) for the owner
  to amend.

**Answered questions (owner, 2026-12-05).**

- **Q1 — provider examples in a public package.** Answer: the shared
  `references/rights.md` may name Kenney (CC0) and Sonniss (GDC bundle terms that
  depend on the download date) as public licence examples. It states no
  consumer's holdings, rights records or qualification outcomes.
- **Q2 — Athens's existing audio.** Answer: the committed aggregate record and
  its cue-named renders stay untouched as pre-receipt history the helper does not
  verify; the Athens context labels them so. New selections use per-cue receipts.

## Acceptance

- **AC01:** `acquire-audio` appears in `mask-source.json` and the README catalog,
  and the documented local checks pass with its tests run by the test driver.
- **AC02:** A tracked check kept outside the package fails when a package file
  contains either consumer repository name or an absolute native path (POSIX
  root, drive letter, UNC or share URL). A closeout scan of everything this work
  added to AgentSkills, using a term list drawn from both consumer sources and
  left uncommitted, finds none of the content the privacy boundary excludes.
- **AC03:** A table reported to the owner maps each numbered step, gate and
  rights rule of both source packages to a shared instruction, a disclosed
  reference or a consumer project context, with no row unmapped; the closeout
  records only that outcome.
- **AC04:** The helper refuses a receipt whose bytes, LFS pointer, rights note,
  rights grant or approval disagree; refuses a Roblox-platform receipt with an
  out-of-profile delivery or unallowed `platform_host`; and accepts the same
  delivery under a `null` platform.
- **AC05:** After the push, AITO's `mask status --check --json` reports
  `acquire-audio` ready at the pushed revision, both discovery links resolve to
  the shared package, `git ls-files` lists neither former local path, the project
  context is tracked, and unrelated working-tree changes are still uncommitted.
- **AC06:** After the push, Athens's `mask status --check --json` reports
  `acquire-audio` ready at the pushed revision, the discovery links resolve to
  the shared package, the helper's `measure --help` runs through the link, the
  project context is tracked, and `git status` shows no change under
  `docs/rfcs`, `docs/issues` or `audio`.
