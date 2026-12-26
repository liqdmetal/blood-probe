# KLL batch quantiles

Apply [quantiles.patch](quantiles.patch) after [round 14](../round14/README.md).
The input kll.blood SHA-256 is
`8d51da7850350a59f77df037810ce9bf9f12d25b4d68ce20b40fd30c357864b5`.
The two patches applied to the original snapshot produced exactly the source
and tests checked here. Tested with Blood 0.0.21 on Linux x86-64.

Endpoint-only batches read the stored min and max directly. For nondecreasing
batches at least as long as the retained sample, one cursor walks cumulative
weights in O(samples + requests) after building the view. Other batches use
binary search on a shared slice. The scalar and batch paths share the same
rounding and clamping function.

All 43 package tests passed with verdict caching disabled. Three new tests
cover 6,156 comparisons with scalar queries, empty and invalid inputs,
repeated ranks, exact endpoints, sparse batches and a final out-of-order
request. Check and lint exited successfully. Lint suggested a for-else loop
for endpoint detection and flagged two existing test clones.

## Reproduce

From the round 14 source tree, set PROBE to this directory.

```sh
cp -R "$PROBE/qbench" apps/
blood build apps/qbench -o ./q-before
patch -p1 < "$PROBE/quantiles.patch"
BLOOD_NO_VERDICT_CACHE=1 blood test pkg/sketch
blood check pkg/sketch
blood lint pkg/sketch
blood build apps/qbench -o ./q-v2
for mode in dense mixed sparse ends; do
    echo "$mode"
    taskset -c 3 python3 "$PROBE/measure.py" ./q-before ./q-v2 "$mode"
done
```

Each process inserts 100,000 values at k=200. Dense and mixed perform
2,000 calls with 4,097 ranks each. Mixed uses a fixed permutation. Sparse
and ends perform 50,000 calls with five ranks and two endpoints respectively.
The benchmark samples one output per call. The tests check every output
against scalar queries on separate data.

| Workload | Original median ms | Patched median ms |
| --- | ---: | ---: |
| Dense ordered | 159.11 | 62.64 |
| Mixed | 96.55 | 93.99 |
| Sparse | 66.34 | 66.48 |
| Endpoints | 64.49 | 1.89 |

[Raw times](timings.txt) include startup and setup, one warmup excluded,
seven alternating pairs pinned to one CPU. The shared rig showed substantial
timing variation. The two final runs measured 2.55x and 2.54x for ordered
batches and 34.10x and 34.21x for endpoints. Treat small differences in
the controls as inconclusive. These are synthetic workloads.
