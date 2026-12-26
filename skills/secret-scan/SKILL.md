---
name: secret-scan
description: Scan a Git checkout, its history or a release folder for secrets, investigate the findings, or add the scan to a commit hook or release step.
---

# Secret scan

Run this skill's `scripts/secret_scan.py` from the project with Python 3.11+.
It runs a pinned BetterLeaks and never prints a matched value.

```sh
python3 -B .agents/skills/secret-scan/scripts/secret_scan.py COMMAND
```

| Command | Scans |
|---|---|
| `staged` | The index, as the next commit will record it |
| `tracked` | Tracked files as they are on disk |
| `history` | Every commit on every local ref, including deleted files and archives |
| `all` | `tracked`, then `history`. Use it before a release. |
| `folder PATH` | Every file under PATH, such as an unpacked release |
| `setup` | Installs the pinned program once per user. Only this command uses the network. |

Read [project setup](references/project-setup.md) before you add a hook or
release step, or change `.mask/skill-config/secret-scan/config.toml`.

## Read the result

- **0**: complete and clean.
- **1**: complete, with findings. Each line gives a file, line and rule, plus
  `last_line` when the match spans lines and a commit for history.
- **2**: incomplete or failed. This is never a pass, even with no findings. Fix
  the named cause and scan again. It includes a scan of files that did not read
  every byte.
- **130**: interrupted.

`[hidden]` in a path replaces a secret the scanner recognized in the file name.

A clean result does not prove that there are no secrets. Binary files are searched
as raw bytes, so a secret inside a compressed one stays hidden. PDFs are not read,
nor are programs, documents and databases inside archives. Neither are Git LFS
objects, submodules and commit messages. macOS blocks the scanner's network access. Other systems do not.

## Handle a finding

Treat each finding as real until its source shows otherwise.

1. Open the file at that line without copying the value into chat, logs, issues
   or commits. Never test whether a credential works.
2. For a real secret, tell the owner to revoke it first. Deleting the line
   leaves it in history. Rewriting history needs the owner's approval.
3. For a synthetic value, prefer building it at runtime so no exception is
   needed. Otherwise propose an exact exception and let the owner decide.

Never bypass the scan with `--no-verify`, an ignore file or an allow comment. The
scanner disregards the last two.
