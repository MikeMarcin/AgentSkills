# Authoring wizard definitions

```json
{
  "schema_version": 1,
  "id": "device-check",
  "title": "Prepare the test device",
  "steps": [
    {"id": "connect", "title": "Connect the device",
     "instruction": "Connect the test device and unlock its screen.",
     "expected": "The device appears in the agent's device listing.",
     "response": "observation"},
    {"id": "choose", "title": "Choose the display size",
     "instruction": "Choose the display size you want to inspect.",
     "expected": "A size selected by you.", "response": "choice",
     "options": ["Compact", "Comfortable"]}
  ]
}
```

## Schema and enforceable limits

- Required top-level fields: `schema_version: 1`, portable `id`, `title`,
  nonempty ordered `steps` (**1–200** steps).
- Each step requires unique portable `id`, `title`, `instruction`, `expected`
  and `response`. Optional `url` opens an HTTP(S) link. Text renders literally
  (never HTML); shell commands, scripts and handlers are rejected.
- Portable IDs match `[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}`.

| Response | Intake value | Who records it |
|---|---|---|
| `observation` | `{"summary": "...", "evidence": "path or concise result"}` | Agent via CLI |
| `ack` | `true` | Human (when unobservable) |
| `choice` | One exact entry in `options` (**2–30** unique strings, ≤500 chars each) | Human |
| `text` | Nonempty non-secret text (≤8,000 chars) | Human |

## Step design rules

- Steps complete strictly in order (the page can inspect other steps but cannot
  bypass a pending prerequisite). Completed answers are immutable — a changed
  procedure or rerun needs a new state directory.
- Keep independent procedures in separate wizard definitions so one human wait
  does not block unrelated work. Never add steps whose sole purpose is
  confirming an already automated action.
- Observation steps display a waiting message until the agent records the
  measured result. Plain `status` returns counts and the next instruction;
  `status --since REV` returns compact events after `REV` without consuming
  them.
