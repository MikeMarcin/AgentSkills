---
name: agent-docs
description: Scaffold local guidance, select instructions and standing specs for a path and task, and check their links, scope and source anchors.
---

# AgentDocs

Use the standard library CLI with an explicit checkout root. For an offline
standalone installation place only `scripts/agent_docs.py` in a new local tools
directory and run it with Python 3.11+. MASK can also select this package.
Neither route needs a service or project-specific profile.

Preview with `python3 scripts/agent_docs.py --root ROOT scaffold`. Inspect the
paths and conflicts and add `--apply` only when scaffold creation is authorized.
Keep the reported digests for rollback. Remove only unchanged created files.
Existing instructions remain authoritative. Keep repository policy in the
checkout. A scaffold is a starting point, never evidence of host loading.
