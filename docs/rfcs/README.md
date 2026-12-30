# AgentSkills RFC tracker

Live RFCs are top-level `RFC-ASK-NNNN-*.md` files. Retained packets under `assets/` are provenance, never a second live RFC/card index. Status vocabulary: Proposed, Accepted, Implementing, Implemented, Auto-Verified, Rejected, Superseded.

The prepublication privacy rewrite changed historical commit IDs and redacted some retained packet bytes. Older revision references and packet checksums record the original work; they are not integrity checks for the redacted history. Use current source and verification commands for current bytes.

Only the main integrator imports, renumbers, edits tracker rules and confirms terminal status after integration. Each RFC has exactly one linked closeout card whose `closeout_for` includes the RFC. Store actual RFC_BASE_SHA before source implementation and record direct acceptance result/commit rows. Live board linkage selects work, not an arbitrary directory listing.

| RFC | Status | Title |
|---|---|---|
| RFC-ASK-0001 | Auto-Verified | Import and adapt the portable implement-rfc workflow |
| RFC-ASK-0002 | Auto-Verified | Agent-operated MASK management skill |
| RFC-ASK-0003 | Auto-Verified | Unified RFC implementation and attended workflow |

| RFC-ASK-0004 | Auto-Verified | Selected skill consolidation and consumer migration |

## Import and verification

Reconcile live IDs before adopting packet IDs. Keep original packet IDs in provenance and record a LIVE_IMPORT mapping including external handoffs. Never rewind counters or recycle reservations. Run `python scripts/verify_documentation.py --root .` after import/integration and before terminal status. When working a lane, status changes are proposals until the integrator revalidates them on main.

## Execution and usage pack

| ID | Status | Scope |
|---|---|---|
| RFC-ASK-0005 | Auto-Verified | Bounded deterministic execution and durable delegation |
| RFC-ASK-0006 | Auto-Verified | Project-aware turnkey usage capture and MASK selection |
| RFC-ASK-0007 | Auto-Verified | Reconciled usage accounting, account limits and task outcomes |
| RFC-ASK-0008 | Auto-Verified | Routing profiles, compact instructions and portable rollout |

| RFC-ASK-0009 | Auto-Verified | Standard implementation worker and independent review routing |

| RFC-ASK-0010 | Auto-Verified | Interactive coordinator and milestone integrators |

| RFC-ASK-0011 | Auto-Verified | Declared MASK workflow readiness for implement-rfc |

| RFC-ASK-0012 | Implementing | Authored milestone plans and outcome-bound continuation |
| RFC-ASK-0013 | Auto-Verified | Optional personal storage for the shared implement-rfc workflow |

| RFC-ASK-0014 | Implementing | Selectable execution strategies and real-code experiments |

| RFC-ASK-0015 | Auto-Verified | Portable RFC authoring and optional grilling |

| RFC-ASK-0016 | Auto-Verified | Audio questions and durable feedback |

| RFC-ASK-0017 | Superseded | [Retired station launcher](RFC-ASK-0017-remote-station-skill.md) |

| RFC-ASK-0018 | Auto-Verified | Attended-review session publication to an optional review hub |

| RFC-ASK-0019 | Auto-Verified | Checked question format and authoring rules for attended-review |

| RFC-ASK-0020 | Auto-Verified | Publish and receive hosted attended reviews |

| RFC-ASK-0021 | Auto-Verified | Route attended reviews by project |
| RFC-ASK-0022 | Auto-Verified | Gemini and Antigravity support for MASK, implement-rfc and attended-review |

| RFC-ASK-0023 | Auto-Verified | One shared acquire-audio skill for AITO and Athens |

| RFC-ASK-0024 | Auto-Verified | Layered multi-source deliveries in acquire-audio receipts |
| RFC-ASK-0025 | Auto-Verified | Semantic disk-hygiene inventory, APFS-aware sizing and diagnosis |
| RFC-ASK-0026 | Auto-Verified | Guarded pruning, worktree decluttering, salvage TTL and periodic watch |

## Spec-driven development toolkit

[Local acceptance](plans/spec-driven-development-toolkit/CONTINUATION.md) ·
[Human handback](plans/spec-driven-development-toolkit/PILOT.md) ·
[Placement decision](plans/spec-driven-development-toolkit/PLACEMENT.md)

| RFC | Status | Scope |
|---|---|---|
| RFC-ASK-0027 | Auto-Verified | [Start with one issue and keep the authored plan](RFC-ASK-0027-issue-first.md) |
| RFC-ASK-0028 | Auto-Verified | [Coordinate workers without moving Markdown files](RFC-ASK-0028-shared-state.md) |
| RFC-ASK-0029 | Auto-Verified | [Bring exact revisions to a human and recover the decision](RFC-ASK-0029-attended-review.md) |
| RFC-ASK-0030 | Auto-Verified | [Install AgentDocs in an unfamiliar repository](RFC-ASK-0030-agentdocs.md) |
| RFC-ASK-0031 | Auto-Verified | [Find improvements and preserve useful experiments](RFC-ASK-0031-improvement.md) |
| RFC-ASK-0032 | Auto-Verified | [Curate guidance and retrieve sealed evidence](RFC-ASK-0032-curator.md) |
| RFC-ASK-0033 | Auto-Verified | [Qualify the toolkit in stages and preserve a way back](RFC-ASK-0033-adoption.md) |
| RFC-ASK-0034 | Auto-Verified | [Keep the existing external tracker and report its real capabilities](RFC-ASK-0034-external-trackers.md) |

## Portable animation

| RFC | Status | Scope |
|---|---|---|
| RFC-ASK-0035 | Auto-Verified | [Acquire and refine a permitted performance](RFC-ASK-0035-portable-motion.md) |

## Board service

| RFC | Status | Scope |
|---|---|---|
| RFC-ASK-0036 | Implementing | [Prove a multi-machine board service in shadow](RFC-ASK-0036-shadow-board-service.md) |

## Attended review pictures

| RFC | Status | Scope |
|---|---|---|
| RFC-ASK-0037 | Auto-Verified | [Compare pictures of the same view inside an attended review](RFC-ASK-0037-image-comparison.md) |
