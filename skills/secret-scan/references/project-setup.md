# Project setup

## Project rules

The default detectors always run on every path. Commit additions to
`.mask/skill-config/secret-scan/config.toml`. A project with none needs no file.

An exception must match one exact value in named files:

```toml
[[allowlists]]
description = "Fake password that proves exports drop it."
condition = "AND"
regexTarget = "secret"
targetRules = ["generic-password"]
paths = ['''^tests/test_export\.py$''']
regexes = ['''^NOT-A-PASSWORD$''']
```

- Paths are relative to the project, or to PATH for `folder`. A file inside an
  archive is `^docs/old\.zip!inner\.txt$`.
- Start every path and value with `^` and end it with `$`.
- A value excused for one rule can then be reported by a broader one, such as
  `generic-api-key`. List both in `targetRules`.
- The config file is scanned too. If the value looks like a token there, add the
  config file to `paths`.
- For history, keep the old path of a file that has moved.

A new detector needs an id that starts with `local-`:

```toml
[[rules]]
id = "local-review-link"
description = "Review link that signs the reader in."
regex = '''https?://[^\s/#"'<>]+/#token=[A-Za-z0-9_-]+'''
keywords = ["#token="]
```

Match the whole credential, not only its token, so placeholder filters do not
drop it. A new detector can also have a `secretGroup`, `entropy` or `filter`.
Anything broader, including replacing or filtering a default detector, is refused.

## Commit hook

`install-hook` adds a pre-commit hook that runs `staged`. `remove-hook` removes
it. Neither changes a different hook. With `core.hooksPath` set, add the printed
line to the existing hook.

All worktrees share the hook. It stops a commit if `.mask.json` selects this
skill but the skill is not installed; `mask register` fixes that. It ignores a
checkout that does not select the skill.

## Release step

Run `all` and stop on any nonzero status. For a packaged artifact, unpack it and
run `folder PATH` on the exact files that will ship. The scan is incomplete if the
scanner did not read every byte of the files other than PDFs. Unpack archives inside
PATH too, because the scanner skips programs, documents and databases in them.

The scanner refuses to run in hosted CI, where logs would show where a secret is.

## Change the pinned scanner

Update `version` and every digest in `assets/release.json` from the official
release, then run this skill's tests after `setup`. They also check the log
messages that show what the scanner skipped. Compare findings on real
projects before and after. Keep version 1: version 2 can send a finding to its
provider to check it.
