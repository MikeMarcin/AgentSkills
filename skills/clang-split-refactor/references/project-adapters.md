# Project adapters

Keep the two build presets, Debug build, formatter, registration hook, protected
spans and runtime overhead policy in the consumer's
`.mask/skill-config/clang-split-refactor/project.md`. For `ipp`, record include
spelling and install the files with the headers.

## Repeat a split

Use an isolated clean copy of the intended source revision for each generation.
Preserve user edits and unrelated untracked files. If the base moves, update the
plan against its new entities. Compare failing tests against a separate clean
baseline using the same configuration.

A consumer script can run `extract --write --report FILE`, apply short
project-specific fixes, prune and format. Keep repeated decisions in the plan.
Do not regenerate while builds or tests are reading the files.

## Register files

Use the [registration hook](plan-schema.md#register-hook) for build lists.
For a manifest or digest contract, a project-owned `register.command` reads
the newline-delimited `CLANG_SPLIT_FILES`, updates the corresponding lists,
then asks the project's contract checker for the new digests. Only refresh
pins the project permits. Surface changes to review-bound spans before
accepting new digests.
