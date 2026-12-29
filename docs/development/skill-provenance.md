# Skill provenance and licensing

On 2026-10-14 the owner adopted the root [MIT License](../../LICENSE) for original
contributions to AgentSkills and ManageAgentSkills. That grant covers this
library's original instructions, helpers and documentation; it does not replace
third-party copyright or license notices or change the origin of retained imports.

Author-rfc, grill-rfc and grill-me retain Matt Pocock's complete MIT notice in
their package `LICENSE` files. Writing-for-agents retains the complete upstream
notice in its package [README](../../skills/writing-for-agents/README.md).
Those files and retained reference notices remain byte-identical at adoption.
Preserve the applicable notices when copying or distributing adapted content.
Each skill package also carries the complete original-contribution MIT notice,
so an individual MASK installation retains it. For author-rfc, grill-rfc and
grill-me it is named `LICENSE.original`, alongside the unchanged upstream
`LICENSE`; other packages use `LICENSE`. Writing-for-agents retains its upstream
notice separately in the package README.
Historical seed and import records below continue to describe their original
sources and verification; the root license is not a new verification of those
upstream rights or an alteration of their provenance.

## Original workflow import

implement-rfc imported unchanged from supplied SRV portable archive. Original archive SHA-256: 1043f25111969b1270870b566a705f22e6f6cb253d1a4ff0de3a0c2461cc4a90. All 39 retained source files compared byte-for-byte to the supplied clean seed. See docs/rfcs/assets/mask-v1-2026-09-05/SEED-PROVENANCE.json. This import precedes shared-consumer adaptation.

On 2026-09-05, ASK-0007 refreshed the canonical skill from the local
SampleReview `.agents/skills/implement-rfc` source at
`c609655bc615e79e8e17eefc198c89861de0d90f` (portable schema-validated board
bookkeeping). Its parent payload matches the original 39-file seed, so the
refresh applies that commit's skill delta while retaining AgentSkills'
shared-consumer changes. The Claude skill is a generated shim, not the source.

The refresh imports the board model, validate/queue/move CLI, card schema,
bookkeeping reference, optional project policy and focused tests. The new CLI
uses the shared external-context resolver; tests use disposable consumer
contexts. The card schema also preserves this library's existing
`external_depends_on` references and `platform` labels. External integration
evidence remains an agent check; platform eligibility uses configured lanes.
SRV policy is retained only in the historical example. Source digests
are regenerated locally; SRV runtime adapters, embedded active context,
`.DS_Store` and Python caches are excluded. SampleReview and consumer
configurations are unchanged.

## Selected personal and project imports

The seven user-approved packages imported on 2026-09-05 are recorded in
[selected import provenance](selected-skill-imports-2026-09-05.json). Four personal
packages retain authored bytes, excluding caches. TRELLIS and concept-art retain
existing external formats; AST-specific sprite tooling stays in AST. The original
installation inventory and restorable backups are machine-local under
`~/.mask/migration-backups/selected-skills-2026-09-05/`.

## Adapted writing-for-agents

On 2026-09-11, ASK-0071 added `skills/writing-for-agents`, adapted from Matt
Pocock's MIT-licensed `writing-for-agents` (mattpocock/skills at `3cca18b`,
skill tree `ad29258`). The two upstream files are byte-identical to the
editorial copies retained under `docs/rfcs/assets/*/reference/writing-for-agents/`.
The package README records the adaptations and retains the upstream notice. No
project or personal selection changed.

ASK-0160 condensed the adaptation and its MASK mechanics reference while
preserving the upstream notice. Earlier versions retained more of the upstream
wording for comparison. The original card's rewrite evidence describes revision
`096f3c8`. The RFC-ASK-0008/0010 additions are this library's own.

## Portable RFC authoring and grilling

RFC-ASK-0015 / ASK-0093 adds `author-rfc`, `grill-rfc` and `grill-me`. Adapted
material comes from Matt Pocock's MIT-licensed `mattpocock/skills` at
`d81f3a183412e71a5b1e84ca21bc1a35eea03a60`: `skills/engineering/grill-with-docs`,
`skills/productivity/grilling`, `skills/productivity/grill-me`, and
`skills/engineering/domain-modeling` (including glossary and ADR guidance).
Each adapted package retains the upstream notice in `LICENSE`.

The adaptation consolidates interview mechanics in grill-me, bounds rounds to
three independent questions with explicit answers, supports host discovery and
conversation without mandatory Skill-tool/subagent dispatch, and removes upstream
explicit-only metadata. Domain terminology and significant tradeoff criteria are
adapted into pack-local authoring guidance; live project adoption is separate.
The artifact/readiness/amendment contract and composition with implement-rfc's
existing offline kit are this library's additions. No selections, deployments or
upstream edits are part of this source import.

On 2026-12-02, ASK-0148 adapted yes/no recommendation wording into `grill-me`
from [grilling #1193](https://github.com/mattpocock/skills/pull/1193) (`95249b0`).
It also adapted bold cross-references within pack-local glossary definitions
into `author-rfc` from
[domain-modeling #1485](https://github.com/mattpocock/skills/pull/1485) (`6f7f783`).
The adapted packages carry the upstream MIT notice in their `LICENSE` files.

## Frontend design

On 2026-10-04, ASK-0107 added the original `skills/frontend-design` package. The
user supplied Anthropic's locally installed frontend-design skill as inspiration,
then clarified that the new skill should use original instructions rather than
copy upstream content or include its license. No upstream files are included.

The skill develops general ideas about purposeful visual choices and design
critique into an original workflow covering composition, implementation and
verification for web, mobile and desktop. Platform references and interface
metadata were authored for this package. This change adds the source package and
catalog entry; it does not select or install the skill for existing consumers.

On 2026-11-27, `frontend-design` was renamed to `ux-design` so it is not confused
with Anthropic's `frontend-design` plugin skill. Its scope now includes game UI in
Roblox and custom engines, editors and developer tools, and Qt applications. The
new game UI, Roblox experience, Roblox Studio plugin, editors and tools,
immediate-mode and Qt references are original, as are lessons generalized from
the owner's own projects; no upstream text was added. Live catalog,
source-manifest and preview references use the new name; historical records
retain the original name. This changes the canonical source only; it does not
update existing MASK selections or installed artifacts.

On 2026-12-14, `ux-design` gained visual direction guidance after a comparison
with Anthropic's `frontend-design` plugin skill, version 1.1.1. Its general ideas
informed the change: ground the look in the subject, question habitual defaults,
make structure carry meaning and review by removal. The wording and identity
levels are original. The per-surface stock looks came from designs generated
without any skill for the same briefs. No upstream text was added. This
changes the canonical source only; it does not update existing MASK selections or
installed artifacts.

## Technical book humanizer paragraph rhythm

On 2026-11-17, the paragraph-rhythm check in `skills/technical-book-humanizer/SKILL.md` was informed by [blader/humanizer](https://github.com/blader/humanizer/blob/main/SKILL.md), whose reviewed metadata version was 4.0.0. The addition uses original wording to check recurring paragraph shapes and formulaic openings while preserving technical meaning and useful repetition. No upstream files or other upstream rules were imported. This changes the canonical source only; it does not update existing MASK selections or installed artifacts.

On 2026-11-17, `technical-book-humanizer` was renamed to `technical-humanizer`. The programming-book register remains the default for technical books and manuscripts; other formats follow their medium and supplied voice. The paragraph-rhythm guidance is unchanged. Live catalog, source-manifest, and coauthoring references use the new name; historical records retain the original name. Managed deployment outcomes are recorded in the rename maintenance card.

## Acquire audio

On 2026-12-05, RFC-ASK-0023 / ASK-0149 added `skills/acquire-audio`, merging two
owner-authored sources: the project-local `acquire-audio` skill tracked in AITO
and the draft package retained under Athens's RFC-ATH-0020 assets. The shared
`SKILL.md` and references are rewritten for any consumer. `scripts/audio_selection.py`
adapts the Athens draft's `selection.py`: the media root is a parameter, the
platform-hosting grant is named `platform_host`, and a required receipt
`platform` field selects the Roblox import-profile check. The package carries the
original-contribution MIT notice; no third-party material is included. Each
consumer's libraries, tooling, rights records and precedents moved to its own
`.mask/skill-config/acquire-audio/project.md`; `scripts/check_package_privacy.py`
keeps consumer names and native paths out of the package.

## Secret scan

On 2026-12-25, ASK-0208 added `skills/secret-scan`, which merges the owner's
separate project wrappers around BetterLeaks. The package carries the
original-contribution MIT notice. BetterLeaks is not included: `setup` downloads
the official release and checks the digests in `assets/release.json`. Each
project's detectors and exceptions stay in its own
`.mask/skill-config/secret-scan/config.toml`.

## Checklist

On 2026-12-25 the owner asked for `skills/checklist`, a short original skill
that carries the original-contribution MIT notice. Each project's questions stay
in its own `.mask/skill-config/checklist/project.md`. The same questions are
answered before a spec is accepted and before a feature is merged. It
keeps good-faith work honest and is not meant to be enforced, so it has no
script, hook or landing step.

## Design a specification

`design-spec` uses original instructions informed by the owner's unfinished
architecture manuscript and trials of the existing specification workflow.
The [decision map and manuscript feedback](design-spec.md) stay outside the
package. The skill includes the original-contribution MIT notice and no
manuscript text or project data.

## C++ contracts

`cpp-contracts` ships original instructions, a Python CLI and synthetic quota
examples under the AgentSkills MIT license. The architecture skill owns
`lexer.py`. The [parity check](../../scripts/sync_cpp_lexer.py) keeps an identical
standalone copy so a normal installation needs no sibling skill. The user
supplies GCC and any test libraries. Consumer code stays outside the package.

## Formal verification

`formal-verification` ships original instructions under the AgentSkills MIT
license. It names TLA+ with TLC and Lean as examples and includes neither.
Two product pilots shaped its reachability and existing-test comparisons.
Their code and results stay outside the package. The
[change record](../rfcs/drafts/optional-formal-verification.md) summarizes them.
