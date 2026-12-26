# Round 24 — logging and configuration

Tested on Linux with Blood 0.0.24 and upstream
`33adaffeea9df818beb72cb24057d21e2702e83a`. Run
`bash raw/check-packages.sh /path/to/unpatched-blood` from the probe root.
The runner includes the log package and its internal modules. The separate
OTLP exporter is outside this test. Upstream now includes the round 17 graph
weight edits, so the runner checks whether the exact patch reverses cleanly
before deciding to skip it.

## Zero-capacity rings

For an enabled event with a long target, message and string field, a
zero-capacity ring with a null downstream logger used two heap allocations.
[The patch](log.patch) counts the drop under the ring lock before building
the owned record. The same event used zero allocations after the change.
Span bookkeeping still runs. A chained-ring test checks context, filtering,
forwarding and the number of drops.

The release linter exits with status 1 for three existing sleep_in_test
warnings. The runner compares the full log diagnostics and exit status
before and after the patch. They were identical on this revision.

## Snapshot merging

An empty TOML array carries a replacement rule even though its snapshot
has no entries. Merging three incoming pairs with two distinct keys into
this snapshot used six heap allocations. [The patch](config.patch) moves
the incoming map into place when no earlier entries remain after pruning.
This merge used zero allocations. A separate test replaces a nonempty array
and compares the entire snapshot, including key order and provenance.

Both measurements use std.perf.heap_allocs around the operation only.
They do not include fixture construction or measure elapsed time.

## Reproduce the original counts

In a disposable checkout with PROBE set to the probe root, apply only the
test hunks. Each package should fail one allocation assertion on the
original implementation.

```bash
git apply --include='pkg/log/log_tests.blood' "$PROBE/raw/round24/log.patch"
git apply --include='pkg/config/toml_source_tests.blood' "$PROBE/raw/round24/config.patch"
export BLOOD_NO_VERDICT_CACHE=1
blood test pkg/log
blood test pkg/config
```
