# KLL merge and histogram queries

This patch targets the lab's Blood dev snapshot. The original SHA-256 of
`pkg/sketch/kll.blood` was
`d7906197032791d18b7ff728affa4a7cbe552e9541fb8e43f283f81452a4bf4c`.
The compiler was Blood 0.0.21 (ecd70744) on Linux x86-64.

* Preserve all values when a merge fills a single level exactly. The previous
  code compacted eight values into four. The new test covers every two-way
  partition at k=8, checks each exclusive rank, then inserts the ninth item.
* When the number of split points is at least the sorted view length, advance
  one cursor through the weighted values. Both sequences are ordered, so the
  scan costs O(values + splits). Sparse queries still use binary search.
* Convert cumulative probabilities to bin masses in place, backwards, saving
  a second output vector on both the sketch and view paths.

The dense test checks inclusive and exclusive results against scalar ranks on
exact and compacted data. With just the new tests applied, the original
implementation passed 39/40 and failed the merge assertion (4 != 8).

## Reproduce

From a clean Blood source tree, set PROBE to this directory and run

```sh
cp -R "$PROBE/kllbench" apps/
blood build apps/kllbench -o ./before
patch -p1 < "$PROBE/kll.patch"
BLOOD_NO_VERDICT_CACHE=1 blood test pkg/sketch
blood check pkg/sketch
blood lint pkg/sketch
blood build apps/kllbench -o ./after
taskset -c 3 python3 "$PROBE/measure.py" ./before ./after
```

The benchmark inserts 100,000 observations, builds one sorted view at k=200,
then requests 5,000 inclusive histograms with 4,096 splits each. It samples a
different bin each iteration and checks the accumulated mass. The separate
regression test checks individual bins. Timings include process startup and
setup. One warmup per binary precedes seven alternating pairs on one CPU.

| Binary | Wall times in seconds | Median |
| --- | --- | --- |
| Original | .1888 .1852 .1856 .1867 .1857 .1847 .1862 | .1857 |
| Patched | .0585 .0579 .0579 .0581 .0584 .0584 .0582 | .0582 |

The ratio of medians was 3.19x for this dense workload. Sparse query speed,
other processors and peak memory were not measured.
