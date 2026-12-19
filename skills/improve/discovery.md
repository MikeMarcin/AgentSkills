# Discovery note

Record goal, allowed area, permitted changes, input evidence, effort limit and
the earliest condition that stops the pass. Retain the original brief.

| Observation and reproduction | Expected benefit | Disposition | Owner boundary and check | Link |
|---|---|---|---|---|
| | | correct in scope, duplicate, follow-up, ruled out or note | | |

At stop record elapsed effort, condition reached, changes, findings ruled out,
remaining decisions and the independent issues actually filed. A follow-up
does not extend this brief.

## Worked example

Improve quick-start reliability. Read the guide and three examples for up to
45 minutes. Correct docs only. Finish after the third example or time limit.

| Observation and reproduction | Expected benefit | Disposition | Owner boundary and check | Link |
|---|---|---|---|---|
| First example uses a removed flag | Runnable example | Correct in scope | Guide only, run supported option | Example 1 |
| Second download fails with the known response | Avoid duplicate investigation | Duplicate | Existing release owner checks mirror | Existing REL-0007 |
| Two targets silently choose the second | Prevent wrong install | Follow-up | Installer owner checks explicit target before writes with two targets and a single-target control | New APP-0012 |
| Reordering paragraphs left the same failure | None observed | Ruled out | No issue | Working note |

Stopped after three examples at minute 31. Only the flag correction was in
scope. One synthetic issue records the target-choice finding. The owner still
needs to decide noninteractive behavior. No installer edit was authorized.
