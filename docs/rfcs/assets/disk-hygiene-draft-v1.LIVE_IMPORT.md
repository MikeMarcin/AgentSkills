# Agentic disk hygiene pack: live import

Imported on `main` on 2026-12-07 from the retained provenance pack under
[docs/rfcs/assets/disk-hygiene-draft-v1/](disk-hygiene-draft-v1/README.md)
(design record [DECISIONS.md](disk-hygiene-draft-v1/DECISIONS.md), all material
decisions S1–S5 and D1–D6 settled by the owner).

Pre-import `main` HEAD: `9c0b7c12a5c09cecb1de9a8e5f21f84221c3ec4b`.
RFC_BASE_SHA (import commit): `05d86be0f0feeeda97bc264b37f09748ad2d9208`.
Reservation receipt: `docs/issues/_reservations/ASK-0152--ASK-0158--f5b7fa7e2352.json`.
Adopted live milestone plan: [docs/rfcs/plans/agentic-disk-hygiene/milestone-plan.json](../plans/agentic-disk-hygiene/milestone-plan.json).

## ID mapping (AgentSkills live scope)

| Draft ID | Live ID | Live path |
|---|---|---|
| `RFC-DRAFT-0001` | `RFC-ASK-0025` | `docs/rfcs/RFC-ASK-0025-disk-hygiene-inventory-and-diagnosis.md` |
| `RFC-DRAFT-0002` | `RFC-ASK-0026` | `docs/rfcs/RFC-ASK-0026-disk-hygiene-pruning-declutter-and-watch.md` |
| `DRAFT-0001` | `ASK-0152` | `docs/issues/20-ready/ASK-0152-scanner-apfs-and-liveness.md` |
| `DRAFT-0002` | `ASK-0153` | `docs/issues/10-backlog/ASK-0153-worktree-classification-and-multipliers.md` |
| `DRAFT-0003` | `ASK-0154` | `docs/issues/10-backlog/ASK-0154-closeout-inventory-and-diagnosis.md` |
| `DRAFT-0004` | `ASK-0155` | `docs/issues/10-backlog/ASK-0155-guarded-prune-plan-and-apply.md` |
| `DRAFT-0005` | `ASK-0156` | `docs/issues/10-backlog/ASK-0156-periodic-watch-and-alerts.md` |
| `DRAFT-0009` | `ASK-0157` | `docs/issues/10-backlog/ASK-0157-cold-archive-offload.md` |
| `DRAFT-0006` | `ASK-0158` | `docs/issues/10-backlog/ASK-0158-live-machine-validation-and-closeout-pruning.md` |

## Deliberate exclusions (cross-repository scope)

Per settled decision **D5** in [DECISIONS.md](disk-hygiene-draft-v1/DECISIONS.md),
the companion `BetterPullReview` RFC and cards are **not** imported into
`AgentSkills`'s live RFC tracker, issue board, or adopted milestone plan:

- `RFC-DRAFT-0003` (`rfcs/RFC-DRAFT-0003-bpr-shared-cpm-source-cache.md`)
- `DRAFT-0007` (`issues/DRAFT-0007-bpr-shared-cpm-source-cache.md`)
- `DRAFT-0008` (`issues/DRAFT-0008-closeout-bpr-shared-cpm-source-cache.md`)
- Draft milestone `bpr-shared-cpm-cache`

Those artifacts remain retained in `docs/rfcs/assets/disk-hygiene-draft-v1/` as
immutable pack provenance and are handed off for separate import and execution in
`BetterPullReview` through its own RFC and issue tracker.
