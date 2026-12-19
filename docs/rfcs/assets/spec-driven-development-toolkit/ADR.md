# ADR 1 · Where Curator belongs

**Proposed for the first release.** Ship Curator as an optional AgentDocs module. A maintainer who wants to find the applicable instructions in a fresh repository can install AgentDocs alone. A team with a directory of experiment reports or review exports can enable the module, point it at that directory and skip scaffolding a handbook.

The shared work is deciding which sources are in scope, where a statement came from and which revision it applies to. One configuration owner for roots and exclusions prevents a history scan from silently widening the repository boundary. Curator owns its own policy section, input mappings and history catalog. Archive libraries and adapters load only on request. No separate process or service is required.

Building everything into core would make simple installations support archives they never use. A separate tool would add another release process, root resolver and policy boundary before an independent consumer has demonstrated a need. See the [comparison and acceptance](rfcs/RFC-DRAFT-0006-curator.md#choose-an-optional-agentdocs-module).

**Revisit extraction** when a real consumer must curate non-document records without installing the core, a different team must operate retention under a separate permission or release boundary, or measured dependency size or release coupling impairs standalone adoption. First prove the same path descriptors, history IDs and review diffs work against an independent reader. Preserve the catalog and links across any split. A new input type alone is a reason to add an adapter.
