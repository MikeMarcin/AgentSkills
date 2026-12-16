---
schema: "implement-rfc.card.v1"
id: "ASK-0163"
title: "Remove turn caps from workers, reviewers and scout"
status: "Done"
rfcs: []
depends_on: ["ASK-0144"]
acceptance: [{"criterion":"Rendered Claude frontmatter omits maxTurns for scout, workers and reviewers; retains utility 20 and test runner 56","outcome":"pass","revision":"81acc8bd0b06ce422572691266ca95ab779da2a5","evidence":{"kind":"command","detail":"Rendering every role from the committed config showed no maxTurns for rfc-scout, rfc-worker, rfc-worker-deep, rfc-reviewer, rfc-reviewer-critical, rfc-implementer and rfc-integrator, and maxTurns 20 and 56 for rfc-utility and rfc-test-runner. Gemini mainAgent stayed true only for the integrator and implementer. The roles schema accepts the uncapped roles and still rejects rfc-utility without max_turns. The existing 'background' field mismatch in the schema predates this change."}},{"criterion":"Renderer tests and portable source validation","outcome":"pass","revision":"81acc8bd0b06ce422572691266ca95ab779da2a5","evidence":{"kind":"command","detail":"Portable source validation passed after regenerating the source manifest. 25 renderer tests, the standard-worker target test, 12 target-checker tests and the full scripts/run_tests.py suite passed (implement-rfc: 471 tests, 3 skipped). The documentation check reported 0 structural violations. Installed consumer agents were not redeployed."}}]
---

# Remove turn caps from workers, reviewers and scout

Native Claude turn caps on implement-rfc leaf roles interrupt productive work
instead of bounding runaway agents. Retained local Claude history (all
projects, mostly BetterPullReview) shows 170 capped rfc subagents and 387
`SendMessage` resumes to them; nearly all completed normally after resume.

| Role | Cap | Dispatches | Capped |
|---|---|---|---|
| rfc-worker | 56 | 242 | 87 |
| rfc-worker-deep | 56, then 200 | 82 | 52 (25 at 200) |
| rfc-reviewer | 40 | 50 | 9 |
| rfc-reviewer-critical | 56 | 65 | 7 |
| rfc-scout | 28 | 113 | 9 (5 abandoned or left capped) |
| rfc-utility | 20 | 71 | 0 |
| rfc-test-runner | 56 | 13 | 0 |

Workers that finished without reaching the cap used a median of about 53
model calls, so the 56-turn cap sat at the median. Raising the deep worker to 200 (ASK-0144) did not
remove resumes.

Make rfc-worker, rfc-worker-deep, rfc-reviewer, rfc-reviewer-critical and
rfc-scout uncapped like the integrator and implementer. Keep rfc-utility at 20
and rfc-test-runner at 56. Scoped briefs, integrator `TaskStop` and the
headless companion's own max-turns plus deadline remain the runaway controls.

Verify rendered Claude frontmatter omits `maxTurns` for the uncapped roles
and retains it for utility and test runner, with renderer tests and portable
source validation.
