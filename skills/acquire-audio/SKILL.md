---
name: acquire-audio
description: Source sound effects, stingers, ambience or existing music for a game or product cue list library-first, freezing digest, rights and measurement evidence and preparing A/B auditions. Use to fill or replace cues, qualify a recording's rights, retain adopted audio in a repository, bind a platform asset such as a Roblox sound, or reproduce and verify a selection. New music generation is out of scope.
---

# Acquire audio

A library-first selection turns a cue list into frozen, re-verifiable
**candidates**. A human verdict on exact digests turns a candidate into an
adopted recording. A candidate is discovery evidence: admission, cooking,
upload and runtime binding belong to the owners the project names.

The helper is `<skill>/scripts/audio_selection.py`, resolved against the
directory containing this `SKILL.md`. It needs Python 3.11+ and prints JSON:
`measure FILE` and `render SOURCE... RECIPE.json NEW_OUTPUT.wav` use FFmpeg and
FFprobe; `verify` checks a repository-retained selection with Git.

## 1. Establish the consumer contract

Read `<consumer>/.mask/skill-config/acquire-audio/project.md` and resolve its
paths against the consumer. It names the libraries and providers, rights records,
catalog and search tooling, **retention mode** and media root, listening
location, delivery platform, owners, precedents and verification commands.
Without it, inventory the consumer and ask the operator for the library and rights
facts before searching; another project's libraries and rights never carry over.

Library mount roots and catalog caches are machine facts. Take them from the
project context where it records them, otherwise from the operator at run time.
Durable files record library-relative locators only: no mount root, native path,
account or machine name.

Before each branch, read its reference:

| Branch | Read |
|---|---|
| Qualifying any recording, before copying, sharing or uploading it | [Rights](references/rights.md) |
| Retention mode is repository retention | [Repository retention](references/repository-retention.md) |
| Delivery platform is Roblox | [Roblox](references/roblox.md) |

## 2. Write the cue sheet

Read the requesting card or RFC when one exists, the product owner's decisions,
and the code that raises each event and presents it to the player. Write one row
per requested cue: stable cue ID, trigger and its owner, audience,
the difference the listener must perceive, duration window, loop or one-shot,
mix priority, budget, and the non-audio equivalent where gameplay needs one. A
cue, a recording, an audition and a platform asset are distinct identities;
several cues may share one recording. Ask for a field the request and code leave
open rather than inventing it. Done: every cue the request names has a row, and
no row exists the request did not ask for.

## 3. Search library-first

Search the verified local catalog snapshots with the project's search tooling and
rights policy. Search reads snapshots only; it opens no source file and needs no
mount. With no catalog, a provider and pack named for the cue permit a bounded
listing. Record each query, the catalog generation or listing date, and the
result set.

Shortlist two or three items per cue by description, duration and technical
shape. A filename or pack title is a hint about mood, never proof of sound or
rights. When nothing fits, record the gap. An unindexed pack or an external page
is a separately labelled source with its own licence evidence; acquiring a
provider or accepting terms is the operator's attended act. Catalogs and search
indexes stay out of repositories.

## 4. Freeze the evidence

Freeze every shortlisted candidate. Open only those originals, through the
supplied mount, and leave them unchanged. For each one record the provider, library-relative locator,
catalog item and generation, SHA-256 and byte size, rights disposition, decoded
format, channels, sample rate, full-decode frame count, duration, integrated
loudness, true peak and meter build; `measure` returns these. Record a short
transient below the loudness gate as unmeasurable, with its peak, duration and
listening evidence. Record loop boundaries in frames.

Freeze by retention mode:

- **External originals:** originals stay in the library. Write a per-selection
  script with a `--verify` mode that reopens the catalog, rehashes and fully
  decodes every original, recomputes the measurements and compares the frozen
  manifest byte for byte. Done: `--verify` passes on a fresh run.
- **Repository retention:** follow [Repository retention](references/repository-retention.md).

## 5. Audition and record the verdict

Offer at most two frozen candidates per cue (A/B), level-matched with static gain
only. Record the trim,
gain, downmix, resampling and endpoint ramps; `render` applies a `pcm16-v1`
recipe to one source, or a `layers-v1` recipe that mixes trimmed, pitched,
filtered layers of several retained sources
([repository retention](references/repository-retention.md#layered-deliveries)). Put auditions in the project's listening location with a README stating
the cue, candidates, measurements, rights and what is still unheard. Note
clicks, start and end silence, repetition and small-speaker intelligibility.
Hear loops across at least three wraps. Hear the exact delivery at its intended
gain in context, or record that the in-context check is pending.

A verdict covers only the digests heard. A changed file, edit, gain, rate or
source is a new version that needs its own listen. Record a rejection with its
reason beside the selection it rejects. When the human should decide
in a review session, hand the auditions to the `attended-review` skill.

## 6. Adopt and hand off

Adopt only an approved delivery whose rights are cleared, under the retention
mode; a pending in-context check blocks binding, not retention. A replacement
after a rejection is a new versioned selection; the earlier one stays as history.
Bind a platform asset only through the platform reference, after an authorized
import, and record the binding where the project context says. Committing,
pushing and uploading each need the operator's authorization.

Report: cue IDs filled and still open; source and delivery digests; the verdict
and what is still unheard; rights dispositions; replacements; the verification
result; any binding; and the next owner actions (admission, cook, upload,
binding). Keep unperformed checks explicit.
