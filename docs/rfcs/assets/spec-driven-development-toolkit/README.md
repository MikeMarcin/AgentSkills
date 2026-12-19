# Spec-Driven Development Toolkit

**Portable RFC pack · draft 1 · 19 December 2026**  
Start with one issue. Keep its text in Git. Ask a person for a decision when it will change the work. Make the evidence findable when nobody remembers the conversation.

The first test pairs two workers on separate worktrees. They retry an import, file a new card midway, race to claim it and recover a lost reply. A human reviews a specific revision. A fresh session finds the result and can tell whether the change landed. A separate test recovers archived evidence that ordinary search no longer finds.

**Recommendation.** Preserve existing project and external trackers. Add an optional shared service for projects that need cross-machine exclusion. Ship AgentDocs independently. Offer Curator as an optional AgentDocs module that can also read plain records and review exports. Keep Attended Review usable by itself. The complete toolkit is an optional preset.

## Start here

| If you want to… | Open |
|---|---|
| Decide whether the design fits | [Decisions, open questions and four readiness facts](DECISIONS.md) · [Curator packaging decision](ADR.md) |
| Review a specific change | [Index of all eight RFCs and 33 proposed cards](INDEX.md) · [Terms](GLOSSARY.md) |
| See the sequence and exit tests | [Rendered milestones](MILESTONES.md) · [Canonical authored plan](milestone-plan.json) |
| Try the design on paper | [Two workers and a separate archive test](PILOT.md) · [Discovery and optimization briefs](BRIEFS.md) |
| Preserve an existing tracker | [Compatibility without the shared service](TRACKERS.md) · [Selected authority](rfcs/RFC-DRAFT-0008-external-trackers.md) |
| Evaluate operational cost | [Rollout and rollback](ROLLOUT.md) · [Sources and limits](SOURCE_MAP.md) |
| Prepare an authorized intake | [Implementation entrypoint](IMPLEMENTATION_PROMPT.md) · [Machine index](packet-index.json) |
| Verify the delivery | [Draft check receipt](DRAFT-CHECKS.json) · [Manifest](manifest.json) · [Plan schema](milestone-plan.schema.json) · [Card schema](issue-card.schema.json) |

## Choose the smallest useful starting point

| Situation | Start with | Add only if needed |
|---|---|---|
| One broken link | One issue with a check | A follow-up if it reveals a wider fault |
| A change to an observable contract | A standing-spec diff beside the code | An RFC for debate and an ADR for lasting rationale |
| Several outcomes with sequencing | An authored plan in a portable bundle | Optional epics, initiatives and evidence-dependent edges |
| A broad goal or a performance target | A discovery brief or a focused experiment | Issue breadcrumbs and durable results |
| An unresolved human choice | A prepared review with evidence | A tracker receipt or a private delivery adapter |
| Too much stale guidance | Scoped AgentDocs discovery | Curator proposals and verified history volumes |

## Who owns what

Git owns the words and the integrated change. The selected backend owns allocation, claims, state and linked receipts. Only projects opting in to the coordinator use its SQLite store. The review producer owns exact decisions. AgentDocs exposes current guidance. Curator proposes changes and keeps history retrievable. None of these tools can grant itself a mandate by following a link.

The portable namespace is `spec-driven-development-toolkit`. Draft IDs are placeholders. The bundled plan is the execution seed. The existing import procedure still applies until a consumer deliberately adopts a new authority. See the [checks and confirmation](DECISIONS.md#checks-and-confirmation) before choosing scope. All examples and pilot scripts describe proposed behavior. Source archives remain outside this private draft.
