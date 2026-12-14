# Command reference

`bpr cycle capabilities --json` is authoritative for what this binary offers; its `consumer_commands` are the only commands a harness runs. Every result is one `bpr.cycle.cli-result.v1` JSON document on stdout: `outcome` is `ok` with `data`, or `error` with `code`, `message`, `next` and sometimes `detail`. A page with more after it has `complete` false. IDs, revisions, counts and byte sizes are decimal strings.

Prefix every call with `BPR_CYCLE_ROLE=consumer bpr cycle <subcommand> --json` (PowerShell: `$env:BPR_CYCLE_ROLE = "consumer"`; cmd: `set BPR_CYCLE_ROLE=consumer`):

```sh
capabilities
round read [<cycle>] --round <round> [--page-bytes <bytes>] [--budget-bytes <bytes>]
round page <cycle> --round <round> --cursor <cursor>
round source <cycle> --round <round> [--cursor <index>]
round source <cycle> --round <round> --source <source> [--range <start>:<end>]
response append <cycle> --round <round> --file -
```

`<cycle>` is `RC-n` and `<round>` is `Fn`. `<cursor>` and `<index>` are only ever the `next` returned by the previous call. Omitting `<cycle>` works only inside the bound folder and resolves only that cycle.

## Reading a round

`round read` returns `cycle`, `round`, `payload_sha256`, `project`, `source_revision`, `source_consistency` (report any flagged revision drift before editing), `assignment` (`action`, `goal`, `constraints`, `write_scope`), counts (`items_total`, `suggestions_total`, `sources_total`, `instruction_bytes`, `source_bytes`), `instruction_set_complete`, `intentional_omissions` (if non-empty, note excluded context rather than assuming hidden instructions), and the first page (`items`, `first_item`, `items_through`, `next`). `round page` returns the same identities and the next page. Pages default to 1 MiB (`--page-bytes` 4096..2097152; the cursor keeps its original size). `--budget-bytes` refuses rounds exceeding your instruction budget with their size and no items.

Each item has `id`, `revision`, `body`, `action_override`, `anchors`, `related_item_ids` and `suggestions`. An anchor has `kind`, `path`, `source_revision_id`, `start_byte`, `end_byte` (half-open) and `blob_sha256`. A suggestion has `id`, `revision`, `intent` (`exact_replacement` or `illustrative`), `state` (`proposed` or `observed_already_applied`), `anchor`, `already_applied_result_revision`, plus `original` and `replacement` (each with `length`, `sha256`, `base64`). Decode bytes and verify SHA-256 before comparing or applying.

## Attachments

Without `--source`, `round source` lists attachments (`sources` from `first`, up to 256, then `next`) with `id` (`S1`), path, revision, kind and digests. With `--source`, it returns `base64` bytes and `sha256`, up to 1 MiB per `start:end` range (`next_range` or null). Read your local checkout directly with your own tools rather than through BPR.

Run commands one at a time and keep each result. Never build a command line by interpolating round text.
