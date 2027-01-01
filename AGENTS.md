# AgentSkills: agent instructions

Read README.md, CONTRIBUTING.md, docs/rfcs/README.md, docs/issues/README.md, the requested live RFC and card, and the nearest nested AGENTS.md. Use the portable implement-rfc workflow with this repository's `.mask/skill-config/implement-rfc/` context. The shared skills are deployed through managed links. Verified bootstrap copies are retained outside discovery roots; use README.md for current setup and consumer-context guidance.

This is the canonical skill library. implement-rfc is imported first; manage-agent-skills second. Program runtime code belongs in ManageAgentSkills. Edit shared specification code and guides only in the [spec-toolkit-core](skills/spec-toolkit-core/README.md) skill. Commands hold no copies.

Routine skill management uses `mask ... --json`, or the known absolute Python entrypoint if PATH is not configured. Inspect capabilities/state and preview meaningful changes. Preserve incremental versus exact-set intent. Never edit MASK's internal state or bypass a collision with destructive shell commands.

Preserve unrelated changes; stage explicit paths. No publication, credential grants, permission changes, unrequested Git push or out-of-scope consumer migration. Test in temporary fixture roots/local bare remotes. No daemon, fleet sync, marketplace, force overwrite or copy fallback. The one exception is the shadow board service in `services/board/` ([RFC-ASK-0036](docs/rfcs/RFC-ASK-0036-shadow-board-service.md)). Deploying it, enrolling a machine or project and switching a live board each need explicit owner scope. Reorient from live boards and recorded closeouts after interruption.
