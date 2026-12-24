**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<path d="M48 90 Q50 -60 52 90" fill="none" stroke="black" stroke-width="16"/></svg>' | ./svgpx
```
<details><summary>Test program: <code>apps/svgpx</code>, prints the RGBA value of a few pixels</summary>

`package.blood`
```blood
Package {
    name: "svgpx"
    src: "."
    entry: "svgpx.main"
    ffi: Ffi {}
    deps: [Dep { name: "svg" }]
}
```
`main.blood`
```blood
namespace svgpx

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        match (try svg.render(s, 0, 0)) {
            .Ok(p) => {
                let at: [(u64, u64); 6] = [(50, 2), (15, 15), (40, 40), (50, 50), (50, 10), (90, 50)]
                for (x, y) in at {
                    let i = (y * p.width + x) * 4
                    o.push_str("($x,$y)=${p.pixels[i]},${p.pixels[i + 1]},${p.pixels[i + 2]},${p.pixels[i + 3]} ")
                }
                o.push_byte('\n')
            }
            .Err(_) => o.push_str("ERR\n")
        }
    }?
    0
}
```
</details>

**Expected vs actual**
- Expected: a rounded tip. Pixel (50,2) is empty in resvg, CairoSVG and Skia.
- Actual: a spike above the tip. Pixel (50,2) is `0,0,0,255`.

Other curves lose part of the tip instead, for example `M10 90 C90 10 10 10 90 90` at the same width. `stroke-linejoin="bevel"` is wrong too; `round` avoids the problem.

**Cause**

`flatten_cubic_pts` in `pkg/svg/stroke.blood` turns a curve into points, and `emit_join_pair` applies `stroke-linejoin` at every one of them. The property describes the corners of a path, and a single curve has none inside.

The patch marks points inside a curve and gives them a round join. Real corners keep the requested join, and the test checks that.

**Tested**

- `blood test pkg/svg`: 79 of 79. The new test fails without the source change.
- 500 random thick curves against resvg: 123 were clearly off (more than 30 pixels) before, 63 after. One went from 30 to 31 pixels. The remaining ones I looked at differ by about as much with and without the patch, so they look like something else. I haven't looked into them.

**Patch**

```diff
--- a/pkg/svg/stroke.blood
+++ b/pkg/svg/stroke.blood
@@ -31,6 +31,8 @@
     pub left: Vec<Pt>,
     pub right: Vec<Pt>,
     priv curve_stack: Vec<f64>,
+    /// `smooth[i]` marks `pts[i]` as an interior point of a flattened curve, not a path vertex.
+    priv smooth: Vec<bool>,
 }
 
 pub fn stroke_scratch_new() -> StrokeScratch {
@@ -39,6 +41,7 @@
         left: Vec.with_capacity<Pt>(256),
         right: Vec.with_capacity<Pt>(256),
         curve_stack: Vec.with_capacity<f64>(0),
+        smooth: Vec.with_capacity<bool>(256),
     }
 }
 
@@ -64,6 +67,8 @@
 ) {
     if emitted >= MAX_STROKE_POINTS { return }
     let limit = 16.0 * tol2
+    // Points pushed since the last curve are path vertices.
+    while sc.smooth.len() < sc.pts.len() { sc.smooth.push(false) }
     if cubic_is_flat(x0, y0, x1, y1, x2, y2, x3, y3, limit) {
         emitted = emitted.saturating_add(1u64)
         push_unique_pt(mut sc.pts, x3, y3, eps)
@@ -87,6 +92,10 @@
         sp -= 8
         push_unique_pt(mut sc.pts, stack[sp + 6], stack[sp + 7], eps)
     }
+    // All points of this curve are interior except its end, which is a path vertex again.
+    while sc.smooth.len() + 1 < sc.pts.len() { sc.smooth.push(true) }
+    if sc.smooth.len() == sc.pts.len() { sc.smooth[sc.smooth.len() - 1] = false }
+    else { sc.smooth.push(false) }
 }
 
 priv fn push_arc_fan(mut dst: Vec<Pt>, cx: f64, cy: f64, hw: f64, a0: f64, sweep: f64, tol: f64) {
@@ -211,7 +220,10 @@
     hw: f64,
     st: StrokeStyle,
     tol: f64,
+    smooth: bool,
 ) {
+    // A flattened curve has no corners; `stroke-linejoin` applies to path vertices only.
+    let join: LineJoin = if smooth { .Round } else { st.join }
     let cross = n0.x * n1.y - n0.y * n1.x
     let dot = n0.x * n1.x + n0.y * n1.y
     if std.f64.abs(cross) < 1e-4 && dot > 0.999 {
@@ -221,9 +233,9 @@
         push_inner_join(mut sc.left, p, hw, n0, n1)
         let rn0 = Pt { x: -n0.x, y: -n0.y }
         let rn1 = Pt { x: -n1.x, y: -n1.y }
-        push_outer_join(mut sc.right, p, hw, rn0, rn1, st.join, st.miter_limit, true, tol)
+        push_outer_join(mut sc.right, p, hw, rn0, rn1, join, st.miter_limit, true, tol)
     } else {
-        push_outer_join(mut sc.left, p, hw, n0, n1, st.join, st.miter_limit, false, tol)
+        push_outer_join(mut sc.left, p, hw, n0, n1, join, st.miter_limit, false, tol)
         let rn0 = Pt { x: -n0.x, y: -n0.y }
         let rn1 = Pt { x: -n1.x, y: -n1.y }
         push_inner_join(mut sc.right, p, hw, rn0, rn1)
@@ -316,7 +328,8 @@
             let curr = sc.pts[i]
             let next = sc.pts[if i + 1 == n { 0 } else { i + 1 }]
             let n_next = seg_normal(curr, next)
-            emit_join_pair(mut sc, curr, n_prev, n_next, hw, st, tol)
+            let smooth = i < sc.smooth.len() && sc.smooth[i]
+            emit_join_pair(mut sc, curr, n_prev, n_next, hw, st, tol, smooth)
             n_prev = n_next
         }
         if sc.left.len() >= 3 {
@@ -364,7 +377,8 @@
                 break
             }
             let n_next = seg_normal(sc.pts[i], sc.pts[i + 1])
-            emit_join_pair(mut sc, sc.pts[i], n_prev, n_next, hw, st, tol)
+            let smooth = i < sc.smooth.len() && sc.smooth[i]
+            emit_join_pair(mut sc, sc.pts[i], n_prev, n_next, hw, st, tol, smooth)
             n_prev = n_next
             i += 1
         }
@@ -413,11 +427,12 @@
 
 @inline
 priv fn resume_stroke_sub(
-    mut pts: Vec<Pt>, mut has_sub: bool, mut has_closed: bool,
+    mut pts: Vec<Pt>, mut smooth: Vec<bool>, mut has_sub: bool, mut has_closed: bool,
     sx: f64, sy: f64, mut cx: f64, mut cy: f64,
 ) -> bool {
     if !has_sub && has_closed {
         pts.clear()
+        smooth.clear()
         pts.push(Pt { x: sx, y: sy })
         has_sub = true; has_closed = false; cx = sx; cy = sy
     }
@@ -437,7 +452,7 @@
     let emitted: u64 = 0
     let tol2 = tol * tol
     let eps = tol * 0.05
-    sc.pts.clear()
+    sc.pts.clear(); sc.smooth.clear()
     let has_sub = false
     let has_seg = false
     let has_closed = false
@@ -456,7 +471,7 @@
                 if has_sub && has_seg {
                     emit_subpath_stroke(mut sc, false, st, tol, eps, tf, mut emitted, mut out)
                 }
-                sc.pts.clear()
+                sc.pts.clear(); sc.smooth.clear()
                 sc.pts.push(Pt { x, y })
                 has_sub = true
                 has_seg = false
@@ -464,14 +479,14 @@
                 cx = x; cy = y; sx = x; sy = y
             }
             .Line { x, y } => {
-                if resume_stroke_sub(mut sc.pts, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
+                if resume_stroke_sub(mut sc.pts, mut sc.smooth, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
                     push_unique_pt(mut sc.pts, x, y, eps)
                     has_seg = true
                     cx = x; cy = y
                 }
             }
             .Quad { cx: qx, cy: qy, x, y } => {
-                if resume_stroke_sub(mut sc.pts, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
+                if resume_stroke_sub(mut sc.pts, mut sc.smooth, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
                     let c1x = cx + (2.0 / 3.0) * (qx - cx)
                     let c1y = cy + (2.0 / 3.0) * (qy - cy)
                     let c2x = x + (2.0 / 3.0) * (qx - x)
@@ -482,7 +497,7 @@
                 }
             }
             .Cubic { c1x, c1y, c2x, c2y, x, y } => {
-                if resume_stroke_sub(mut sc.pts, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
+                if resume_stroke_sub(mut sc.pts, mut sc.smooth, mut has_sub, mut has_closed, sx, sy, mut cx, mut cy) {
                     flatten_cubic_pts(mut sc, cx, cy, c1x, c1y, c2x, c2y, x, y, tol2, eps, mut emitted)
                     has_seg = true
                     cx = x; cy = y
@@ -491,7 +506,7 @@
             .Close => {
                 if has_sub {
                     emit_subpath_stroke(mut sc, true, st, tol, eps, tf, mut emitted, mut out)
-                    sc.pts.clear()
+                    sc.pts.clear(); sc.smooth.clear()
                     has_sub = false
                     has_seg = false
                     has_closed = true
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,18 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg stroke-linejoin applies to path vertices, not inside a flattened curve" {
+    // A tight turn: the outer side of the stroke reaches 8 above the curve's top at y = 15.
+    let doc = "<svg width=\"100\" height=\"100\"><path d=\"M48 90 Q50 -60 52 90\" fill=\"none\" stroke=\"#000000\" stroke-width=\"16\"/></svg>"
+    let pic = render_svg_test(doc, 0, 0, 0)?
+    assert px_at(pic, 50, 9) == 0xFF00_0000u32
+    assert px_at(pic, 50, 5) == 0u32
+    // The vertex where the curve meets a line still gets the requested join.
+    let ends: [str; 2] = ["miter", "bevel"]
+    for join in ends {
+        let v = "<svg width=\"40\" height=\"40\"><path d=\"M4 36C4 30 4 20 4 8H36\" fill=\"none\" stroke=\"#000000\" stroke-width=\"8\" stroke-linejoin=\"${join}\"/></svg>"
+        let corner = px_at(render_svg_test(v, 0, 0, 0)?, 0, 4) >> 24u32
+        assert corner == (if join == "miter" { 255u32 } else { 0u32 })
+    }
+}
```
