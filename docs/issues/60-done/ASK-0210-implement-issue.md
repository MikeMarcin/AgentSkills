---
schema: "implement-rfc.card.v1"
id: "ASK-0210"
title: "Implement one live issue through a dedicated skill"
status: "Done"
rfcs: []
depends_on: []
metadata: {"criterion_coverage":["AC01","AC02","AC03"]}
acceptance: [{"criterion":"AC01","outcome":"pass","revision":"d7446e835c5786457bd3a50a2bea61ce353e6867","evidence":{"kind":"observation","detail":"The linked workflow resolved the standalone card and a scoped projection. The multi-card fixture recovered only the selected issue, preserved the sibling, parent RFC and plan, refused a damaged plan and finished the issue with evidence for its exact product commit."}},{"criterion":"AC02","outcome":"pass","revision":"d7446e835c5786457bd3a50a2bea61ce353e6867","evidence":{"kind":"observation","detail":"Two linked consumer contexts and explicit implement-spec forwarding passed. Read-only, dependent, malformed and ambiguous plan paths were exercised by focused tests. Evaluation coverage and routing cases validated structurally. Existing strategy selection checked against the installed and candidate workflows."}},{"criterion":"AC03","outcome":"pass","revision":"d7446e835c5786457bd3a50a2bea61ce353e6867","evidence":{"kind":"observation","detail":"The guarded MASK course against the committed candidate upgraded the prior toolkit to twelve skills, composed the new entry point with the older shared engine, retained every RFC binding during migration, verified standalone installation and preserved all seven guarded live files."}}]
---

# Implement one live issue through a dedicated skill

Follow up on [RFC-ASK-0027](../../rfcs/RFC-ASK-0027-issue-first.md),
[ASK-0165](ASK-0165-spec-entry.md) and [ASK-0198](ASK-0198-toolkit-names.md).
User mandate v2 authorizes building the agreed issue entry point and shipping it.
The implementer owns local changes and verification on main. The coordinator
owns the push and fleet deployment.

## Acceptance

- AC01. Route one live issue to the existing implementation workflow. Preserve
  the consumer's tracker and authority, dependency and plan bindings, exact
  evidence and resume state. Support standalone and linked issues without
  expanding the assignment or declaring the enclosing milestone complete.
- AC02. Keep standing-spec and RFC requests distinct and retain explicit
  `implement-spec` issue compatibility. Cover routing, recovery and scope
  boundaries in skill evaluations and exercise shared helpers from two linked
  consumers, including a multi-card plan and failure cases.
- AC03. Add an individual MASK package and the twelfth spec-toolkit member,
  preserving the five RFC bundle bindings. Verify the committed source through
  disposable individual installation and bundle migrations.

## Continuation

Baseline `fa4b423805eae634509bff9eb176333733632732`. The standalone card owns the
scope and acceptance record.

Local source candidate `d7446e835c5786457bd3a50a2bea61ce353e6867` on main.
Owned source includes the issue and spec entry points, shared implementation
guidance and portable manifest, the MASK source catalog, repository guidance,
and the issue, spec and RFC evaluation and regression cases.

- Exercised the installed board's `inspect ASK-0210` and the installed plan
  helper's `discover --target ASK-0210`. The original claimed card resolved and
  plan discovery returned absent.
- Ran `test_spec_names.py`, `test_milestone_plan.py`, `test_issue_board.py`,
  `test_execution_strategy.py` and `test_skill_evals.py`. All 69 focused tests
  passed. The issue path exercised both linked consumers, a damaged plan, an
  issue projection in a multi-card plan, and issue-scoped acceptance. Initial
  fixture failures from the config output mode, adoption call and sibling
  RFC identity were corrected and rechecked.
- `skill_evals.py check` checked 32 skills and 295 cases structurally.
  `validate_portable_agents.py --source-only` passed. The portable manifest
  refresh also picked up three stale digests for previously committed board
  assets and their test. The installed and candidate strategy resolvers accepted
  the existing strategy selection. The documentation gate and whitespace check
  passed.
- `verify_toolkit.py --source-revision d7446e835c5786457bd3a50a2bea61ce353e6867
  --rfc-revision fa4b423805eae634509bff9eb176333733632732 --upgrade-toolkit`
  passed with ManageAgentSkills `972aae2599178e16c9992dbef594c5d0f98d82d9`.
  It exercised individual installation, composition with the older workflow,
  prior toolkit upgrade and RFC bundle migration through disposable consumers
  and a local bare source. The qualification guard returned success with
  matching before and after digests for all seven selected live files.

The candidate is locally accepted. Evaluation scores from a live model and
host reload observations were outside this fixture verification. All task-owned
verification commands have ended. The coordinator owns the next action, the
authorized push and fleet rollout.
