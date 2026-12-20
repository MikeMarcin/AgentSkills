# Search a bounded listing

Use a local JSON object with the `snapshot`, `as_of`, `coverage` and `hits`
fields of the [results example](examples.json). Supply opaque IDs, safe role
and action tags, timing, and confidence. The reader caps metadata at 4 MiB.
A configured callback can return the same object from a private index.

```python
from acquire_animation import decode, profile
from acquire_animation.search import listing, search

session = profile(root)
query = decode(query_file.read_bytes())
providers = {"listing": listing(catalog_file)}
results, selection = search(session, query, providers, visible)
```

The consumer supplies `visible(session, take, artifact, use)`. Return true only
for current, scoped metadata disclosure (`list`) or preview rights (`view`).
Keep all identity fields safe for that audience. A provider receives
`(session, query)`. Never import a module or follow a path named in a record.

Require exact rig and side roles. Use `unknown` for uncertainty, `none` for
an inapplicable role and `any` only for root mode. Rank by number of exact
tag matches, then take ID and revision. Review the individual landmarks and
timing before choosing. Retain the query, results and selection digests in
private storage. Request an updated listing if the provider is unavailable.
