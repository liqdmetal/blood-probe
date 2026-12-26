# Arrow validity masks and Roaring64 intersections

Tested the packages from anomalyco/blood dev at
`9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67` in an isolated workspace
with Blood 0.0.24 on Linux x86-64. The patches are independent.

## Changes

[Arrow](arrow.patch) removes one temporary bitmap from NullBuffer.and.
Byte-aligned slices use the existing SIMD AND with their byte offsets.
With one shifted operand, the result starts as its compacted copy. With two,
the second shift is combined with the AND. The existing copy operation and
the new path share the word loop and short tail logic. The final byte retains
zero padding even when the input slices have unrelated bits after the end.

[Roaring64](bitmap.patch) rejects disjoint high-key ranges before walking
buckets. When one side has more than 16 times as many buckets, it probes
the remaining suffix of the larger sorted key array. Otherwise it keeps the
existing merge. The cutoff follows the 32-bit implementation and may need
tuning for different data distributions.

## Results

The original tests passed (41 Arrow and 26 bitmap). After patching, all 42
Arrow and 27 bitmap tests ran and passed with caching disabled. Both checks
and lints exited successfully. Arrow reported one existing SchemaBudget
advisory. The new tests compare every validity bit, padding and null count
across 768 combinations with tight input buffers, and compare intersections
in both orders against scalar membership across the ratio cutoff, including
empty and maximum-key cases. Applying the saved patches with zero fuzz
reproduced the tested package files byte for byte.

| Workload | Original ms | Patched ms | Ratio of medians |
| --- | ---: | ---: | ---: |
| Arrow, aligned | 39.37 | 30.34 | 1.30x |
| Arrow, one shifted | 97.77 | 74.81 | 1.31x |
| Arrow, both shifted | 157.35 | 122.81 | 1.28x |
| Roaring64, disjoint ranges | 222.79 | 3.89 | 57.21x |
| Roaring64, uneven overlapping ranges | 224.97 | 6.75 | 33.35x |
| Roaring64, balanced | 23.29 | 23.54 | 0.99x |

[Raw samples](timings.txt) include startup and data construction. Each mode
ran one warmup per binary and seven alternating pairs on one pinned CPU.
The shared host showed scheduling variation in exploratory runs. The
balanced case was about 1% slower. The large ratios apply to synthetic
extremes with one value per high key and repeated queries.

Arrow combines 1,048,573 bits 4,000 times. The large set cases intersect
16,384 buckets with eight for 6,000 calls. The balanced case intersects
256 with 256 for 1,500 calls. The benchmark checks counts. The package
tests independently check contents.

## Reproduce

Set PROBE to the absolute path of this directory and BLOOD_SRC to the
upstream checkout. Run in a fresh empty directory with Blood on PATH.
Choose an available CPU in place of 7 if needed.

```sh
set -eu
git -C "$BLOOD_SRC" archive 9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67 pkg/arrow pkg/lz4 pkg/bitmap | tar xf -
cp "$PROBE/workspace.blood" .
mkdir apps
cp -R "$PROBE/setbench" apps/
for p in arrow bitmap; do blood test "pkg/$p"; done
blood build apps/setbench -o ./before16
for p in arrow bitmap; do
    patch --fuzz=0 -p1 < "$PROBE/$p.patch"
    BLOOD_NO_VERDICT_CACHE=1 blood test "pkg/$p"
    blood check "pkg/$p"
    blood lint "pkg/$p"
done
blood build apps/setbench -o ./after16
for mode in aligned mixed shifted apart skew balanced; do
    echo "$mode"
    taskset -c 7 python3 "$PROBE/measure.py" ./before16 ./after16 "$mode"
done
```
