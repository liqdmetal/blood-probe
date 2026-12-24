**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

In a function with `fails { sketch.Error }`:

```blood
let a = sketch.Kll.new(8, 1)?
let b = sketch.Kll.new(8, 2)?
for j in 0..8 { if j < 4 { a.add(j.to_f64())? } else { b.add(j.to_f64())? } }
a.merge(b)?
```

**Expected vs actual**

| 8 values, `k = 8` | `retained_count` | `rank(0.0, .Inclusive)` | `normalized_rank_error` |
|---|---|---|---|
| added to one sketch | 8 | 0.125 | 0.0 |
| 4 + 4, merged | 4 | 0.0 | 0.20625 |

Half of the values are gone after the merge. `k = 200` with 100 + 100 or 199 + 1 values does the same.

The README says `Kll` "is exact while `n <= k`", and names merges. Apache DataSketches keeps all the values in these cases.

**Cause**

`Kll.merge` in `pkg/sketch/kll.blood` compacts a level when `sz >= cap`. A sketch with one level has `cap == k`, so it is compacted when it holds exactly `k` values. `add` waits for value `k + 1`. The patch makes `merge` wait too when there is only one level.

**Tested**

- `blood test pkg/sketch`: 39 of 39. The new test fails without the source change.
- Thousands of random merges, including totals of exactly `k`: every sketch with `n <= k` stays exact.

Open PR #1447 edits the same function for a different problem (merging sketches with different `k`). I haven't tested the two together.

**Patch**

```diff
--- a/pkg/sketch/kll.blood
+++ b/pkg/sketch/kll.blood
@@ -652,7 +652,8 @@
         let nl: u64 = s.num_levels.to_u64()
         for lvl in 0u64..nl {
             let sz: u32 = s.levels[lvl + 1u64] - s.levels[lvl]
-            if sz >= s.level_caps[lvl] {
+            // A lone level 0 holding exactly `k` items is still exact, as it is after `add`.
+            if sz > s.level_caps[lvl] || (sz == s.level_caps[lvl] && nl > 1u64) {
                 kll_compact_level(mut s, lvl.to_u32())
                 compacted = true
                 break
--- a/pkg/sketch/kll_tests.blood
+++ b/pkg/sketch/kll_tests.blood
@@ -577,3 +577,29 @@
     let r_nan: Result<Kll, Error> = try { Kll.with_error(std.f64.NAN, 1u64)? }
     assert r_nan is Result.Err(Error.InvalidParameter)
 }
+
+test "kll: merge stays exact when the combined count is exactly k" {
+    for k in [8u16, 20u16, 200u16] {
+        let n: u64 = k.to_u64()
+        for split in [1u64, n / 2u64, n - 1u64] {
+            let a: Kll = Kll.new(k, 1u64)?
+            let b: Kll = Kll.new(k, 2u64)?
+            for i in 0u64..n {
+                if i < split { a.add(i.to_f64())? } else { b.add(i.to_f64())? }
+            }
+            a.merge(b)?
+            assert a.count() == n
+            assert a.num_levels() == 1u32
+            assert a.retained_count() == n
+            assert a.normalized_rank_error() == 0.0
+            for i in 0u64..n {
+                assert a.rank(i.to_f64(), .Inclusive)? == (i + 1u64).to_f64() / n.to_f64()
+            }
+            assert Kll.from_bytes(a.to_bytes())?.to_bytes() == a.to_bytes()
+            // One more observation still compacts as it does for a single stream.
+            a.add(n.to_f64())?
+            assert a.count() == n + 1u64
+            assert a.num_levels() == 2u32
+        }
+    }
+}
```
