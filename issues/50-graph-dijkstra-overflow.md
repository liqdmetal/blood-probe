**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

In a function with `fails { graph.Error }`:

```blood
let g = graph.UnGraph.with_capacity<(), u64>(2, 1)
let a = g.add_node(())?
let z = g.add_node(())?
let _ = g.add_edge(a, z, 9223372036854775808u64)?   // one edge, weight 2^63
let d = g.dijkstra_distances_u64(a)?
```

**Expected vs actual**
- Expected: distance `9223372036854775808` to `z`. The package's own `bidirectional_dijkstra_cost_u64(a, z)` returns that.
- Actual: `Error.DistanceOverflow`. With a weight of 2^63 - 1 it works.

No shortest path overflows here. Only the walk from `a` to `z` and back does. A directed graph with `p -> q` (5) and `q -> p` (`u64.MAX - 5`) fails the same way.

Low severity: it takes very large weights, and the result is an error, not a wrong distance. The README promises finite paths only for single-pair queries, so you may see this as an improvement and not a bug. The error itself is documented as the *shortest-path distance* overflowing.

**Cause**

The whole-graph `u64` functions in `pkg/graph/shortest.blood` fail as soon as any scanned edge would overflow, even if its target already has a finite distance. The single-pair ones remember the overflow and go on. The patch does that too, and fails at the end only if such a target never got a finite distance. A real overflow is still an error.

**Tested**

- `blood test pkg/graph`: 30 of 30. The new test fails without the source change.
- 27,000 random graphs checked against exact distances: no differences. Before, 94 of the first 9,000 failed wrongly.

A real overflow is now reported after the search instead of at once. I ran no benchmark. The `f64` Dijkstra and the Bellman-Ford functions behave like the old code, and this doesn't change them.

**Patch**

```diff
--- a/pkg/graph/shortest.blood
+++ b/pkg/graph/shortest.blood
@@ -547,6 +547,16 @@
     .Some(move prefix)
 }
 
+/// Fails [[Error.DistanceOverflow]] when a node entered by an overflowing edge ended the search
+/// without a finite distance. An overflowing walk to a node that has one is never shortest.
+priv fn check_overflowed_u64(dist: [u64], overflowed: [u32]) fails { Error } {
+    for v in overflowed {
+        if dist[v.to_u64()] == U64_INF {
+            fail Error.DistanceOverflow {}
+        }
+    }
+}
+
 // ============================================================================
 // Linked-adjacency Dijkstra kernels (u64 & f64)
 // ============================================================================
@@ -563,6 +573,7 @@
     let n: u64 = adjs.len
     let s: u64 = check_node(start, n)?
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
         dist[s] = 0u64
@@ -580,7 +591,9 @@
                 let lk: Link = links[ei]
                 let w: u64 = weights[ei >> edge_shift]
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(lk.node)
+                    e = lk.next
+                    continue
                 }
                 let nd: u64 = d + w
                 let v: u64 = lk.node.to_u64()
@@ -592,6 +605,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     DistancesU64 { start, dist: dist_vec }
 }
 
@@ -607,6 +621,7 @@
     let n: u64 = adjs.len
     let s: u64 = check_node(start, n)?
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     let pred_vec: Vec<u32> = Vec.filled<u32>(n, NONE_IDX)
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
@@ -626,7 +641,9 @@
                 let lk: Link = links[ei]
                 let w: u64 = weights[ei >> edge_shift]
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(lk.node)
+                    e = lk.next
+                    continue
                 }
                 let nd: u64 = d + w
                 let v: u64 = lk.node.to_u64()
@@ -639,6 +656,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     ShortestPathsU64 { start, dist: dist_vec, pred: pred_vec }
 }
 
@@ -1312,6 +1330,7 @@
 ) -> DistancesU64 fails { Error } {
     let s: u64 = check_node(start, n)?
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
         dist[s] = 0u64
@@ -1328,7 +1347,8 @@
             for idx in lo..hi {
                 let w: u64 = weights[idx]
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(targets[idx])
+                    continue
                 }
                 let nd: u64 = d + w
                 let v_raw: u32 = targets[idx]
@@ -1340,6 +1360,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     DistancesU64 { start, dist: dist_vec }
 }
 
@@ -1353,6 +1374,7 @@
 ) -> ShortestPathsU64 fails { Error } {
     let s: u64 = check_node(start, n)?
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     let pred_vec: Vec<u32> = Vec.filled<u32>(n, NONE_IDX)
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
@@ -1371,7 +1393,8 @@
             for idx in lo..hi {
                 let w: u64 = weights[idx]
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(targets[idx])
+                    continue
                 }
                 let nd: u64 = d + w
                 let v_raw: u32 = targets[idx]
@@ -1384,6 +1407,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     ShortestPathsU64 { start, dist: dist_vec, pred: pred_vec }
 }
 
@@ -3047,6 +3071,7 @@
     let links: [Link] = g.out_links.view_of()
     let edges: [E] = g.edges.view_of()
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     let pred_vec: Vec<u32> = Vec.filled<u32>(n, NONE_IDX)
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
@@ -3066,7 +3091,9 @@
                 let lk: Link = links[ei]
                 let w: u64 = weight_of(edges[ei])
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(lk.node)
+                    e = lk.next
+                    continue
                 }
                 let nd: u64 = d + w
                 let v: u64 = lk.node.to_u64()
@@ -3079,6 +3106,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     ShortestPathsU64 { start, dist: dist_vec, pred: pred_vec }
 }
 
@@ -3192,6 +3220,7 @@
     let links: [Link] = g.half_links.view_of()
     let edges: [E] = g.edges.view_of()
     let dist_vec: Vec<u64> = Vec.filled<u64>(n, U64_INF)
+    let overflowed: Vec<u32> = []
     let pred_vec: Vec<u32> = Vec.filled<u32>(n, NONE_IDX)
     {
         let dist: [u64] = dist_vec.slice_mut(0u64, n)
@@ -3211,7 +3240,9 @@
                 let lk: Link = links[hi]
                 let w: u64 = weight_of(edges[hi >> 1u64])
                 if w >= U64_INF - d {
-                    fail Error.DistanceOverflow {}
+                    overflowed.push(lk.node)
+                    h = lk.next
+                    continue
                 }
                 let nd: u64 = d + w
                 let v: u64 = lk.node.to_u64()
@@ -3224,6 +3255,7 @@
             }
         }
     }
+    check_overflowed_u64(dist_vec.view_of(), overflowed.view_of())?
     ShortestPathsU64 { start, dist: dist_vec, pred: pred_vec }
 }
 
--- a/pkg/graph/graph_tests.blood
+++ b/pkg/graph/graph_tests.blood
@@ -1043,4 +1043,29 @@
     }
     assert fg.bellman_ford_f64(nid(0u64))?.distance(nid(2u64)) == .Some(-80.0)
     assert fcsr.bellman_ford_f64(nid(0u64))?.distance(nid(2u64)) == .Some(-80.0)
-}
\ No newline at end of file
+}
+test "Full u64 Dijkstra ignores overflowing edges into nodes that have a finite distance" {
+    // Undirected single edge: the only overflowing walk goes back to the start.
+    let half: u64 = 1u64 << 63u64
+    let ug: UnGraph<(), u64> = UnGraph.with_capacity<(), u64>(2u64, 1u64)
+    for _ in 0u64..2u64 { let _ = ug.add_node(())? }
+    let _ = ug.add_edge(nid(0u64), nid(1u64), half)?
+    assert ug.dijkstra_distances_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
+    assert ug.dijkstra_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
+    assert ug.dijkstra_u64_by(nid(0u64), |w: view u64| -> u64 { w.to_owned() })?.distance(nid(1u64)) == .Some(half)
+    assert ug.to_csr().dijkstra_distances_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
+    assert ug.to_csr().dijkstra_u64(nid(0u64))?.distance(nid(1u64)) == .Some(half)
+
+    // The overflowing edge into 2 is scanned before the finite route 0 -> 3 -> 2 is settled.
+    let g: DiGraph<(), u64> = DiGraph.with_capacity<(), u64>(4u64, 4u64)
+    for _ in 0u64..4u64 { let _ = g.add_node(())? }
+    let _ = g.add_edge(nid(0u64), nid(1u64), 1u64)?
+    let _ = g.add_edge(nid(1u64), nid(2u64), std.u64.MAX - 1u64)?
+    let _ = g.add_edge(nid(0u64), nid(3u64), 4u64)?
+    let _ = g.add_edge(nid(3u64), nid(2u64), 5u64)?
+    assert g.dijkstra_distances_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
+    assert g.dijkstra_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
+    assert g.dijkstra_u64_by(nid(0u64), |w: view u64| -> u64 { w.to_owned() })?.distance(nid(2u64)) == .Some(9u64)
+    assert g.to_csr().dijkstra_distances_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
+    assert g.to_csr().dijkstra_u64(nid(0u64))?.distance(nid(2u64)) == .Some(9u64)
+}
```
