# Graph reachability and CSS color names

Tested with Blood 0.0.24 on Linux x86-64 using the graph and color packages
from anomalyco/blood dev at 9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67.

## Three independent patches

[Weight updates](weights.patch) fixes a build problem on this toolchain.
The original graph package ran 32 tests and refused six with
`[access] rejected view_escapes` in the node and edge weight setters.
Passing the indexed vector element directly to replace_slot avoids borrowing
through a local slice. With this change alone, all 38 original tests passed.
No public signature changes or new trait bounds.

[Reachability](reachability.patch) follows up to eight forced outgoing edges
before allocating the visited set and queue. A node with one outgoing edge
has no alternative path. At a branch or the limit, ordinary BFS starts from
the last reached node. Both endpoints are validated first. An exploratory
unbounded walk with cycle detection took 2.6x as long on a long cycle and
was discarded. The bounded version still costs about 3–4% on deep chains
and cycles. The added test exercises a cycle, a self-loop, a branch and
both mutable and CSR representations.

[Named colors](color.patch) partitions the sorted list of 148 names by first
letter, filters by length and final letter, then compares the full spelling
with ASCII case folding. Keep the offsets and length bounds in sync with
the list. A test checks every name against its packed value in mixed case
and rejects malformed variants.

The final uncached runs passed 39/39 graph and 38/38 color tests. Both
checks and lints exited successfully. Color had three advisories in the
unchanged primaries file. All patches applied with zero fuzz and reproduced
the tested package files byte for byte.

## Measurements

| Workload | Original ms | Patched ms |
| --- | ---: | ---: |
| All CSS names | 43.88 | 32.24 |
| Eight invalid spellings | 36.02 | 14.35 |
| Graph sink | 14.55 | 1.26 |
| Direct edge | 14.46 | 1.26 |
| Four hops | 16.29 | 2.46 |
| Deep chain | 13.46 | 13.85 |
| Branching chain | 18.31 | 17.79 |
| Cycle, unreachable target | 14.03 | 14.54 |

[CPU 4](timings.txt) and [CPU 7](repeat.txt) each used seven alternating
pairs after one warmup per binary. The table uses CPU 4 medians. CPU 7
showed more variation on this shared rig. Times include setup. Compare
within a row because the work differs. Color uses two million lookups
per run. Short queries use 400,000 calls on a 16,384-node graph. Long
queries use 1,200 calls traversing about 4,000 nodes. These are synthetic
workloads. The benchmark checks hits and reachability, while tests check
the individual color values and graph results.

## Reproduce

From a fresh empty directory, set PROBE to this directory and BLOOD_SRC
to the upstream checkout. Pick an available CPU for taskset.

```sh
set -eu
git -C "$BLOOD_SRC" archive 9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67 pkg/graph pkg/color | tar xf -
cp "$PROBE/workspace.blood" .
mkdir apps
cp -R "$PROBE/querybench" apps/
blood build apps/querybench -o ./before17
blood test pkg/color
blood test pkg/graph || echo "Inspect the baseline refusals above"
patch --fuzz=0 -p1 < "$PROBE/weights.patch"
blood test pkg/graph
patch --fuzz=0 -p1 < "$PROBE/reachability.patch"
patch --fuzz=0 -p1 < "$PROBE/color.patch"
for p in graph color; do
    BLOOD_NO_VERDICT_CACHE=1 blood test "pkg/$p"
    blood check "pkg/$p"
    blood lint "pkg/$p"
done
blood build apps/querybench -o ./after17
for mode in names miss sink direct near deep branch cycle; do
    echo "$mode"
    taskset -c 4 python3 "$PROBE/measure.py" ./before17 ./after17 "$mode"
done
```
