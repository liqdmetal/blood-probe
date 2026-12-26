# Round 20 — metrics and fuzzy

Tested with Blood 0.0.24 on Linux against upstream 3933fa0983e784924c031f257abf0c252341f927.
Run `bash raw/check-packages.sh /path/to/unpatched-blood` from the probe root.
The runner copies the packages, applies all patches, generates the reference
tests, and runs test, check and lint with verdict caching disabled.

## Exponential histogram bounds

For a lower endpoint of 100,000,000 and an upper endpoint eight binary64
steps higher, five bounds fit with two steps between neighbors. The original
function returned an error because the logs rounded together. The new test
failed on the original implementation and passed after [the fix](metrics.patch).

For endpoints within a factor of two, compute the relative change with
`log1p((max - min) / min)` and apply a fraction of that change with
`min + min * expm1(offset)`. Wider ranges keep the original log-space path.
Validation still precedes allocation. Tests also cover 1e-100, 1e100 and
an impossible request for three bounds between two adjacent floats.

## Escaped fuzzy terms

[The parser](fuzzy.patch) identifies syntax markers before decoding escaped
spaces. It reserves the raw payload length once and appends slices into the
result. Escaped spaces always leave a nonempty space and cannot create or
remove any marker.

For the marked token in the new allocation test, exact assertions around
`parse_query_token` measured four heap allocations on the original and one
after the change. The committed test permits at most one. To repeat the
baseline measurement, apply just the fuzzy_tests.blood hunk to an unpatched
copy and change the allocation assertion to `assert allocations == 4u64`.
The measurement excludes tokenization and does not measure latency.

[The differential test generator](oracle.py) embeds the original parser
under a private name. Eight seeds each generate 1,000 queries with syntax
markers, escaped spaces and Unicode. Both query modes must agree on term
count, kind, negation and text. The reference shares the tokenizer and
classification helper with the patched parser.
