**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<linearGradient id="g" x2="0" y2="1"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><path d="M10 80 Q50 -90 90 80 z" fill="url(#g)"/></svg>' | ./svgpx
echo "$S"'<linearGradient id="g"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><path d="M5 15H55" stroke="url(#g)" stroke-width="20"/></svg>' | ./svgpx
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

| document | pixel | `pkg/svg` | expected |
|---|---|---|---|
| 1. gradient on a curved path | (50,50) | `44,0,211,255` | `89,0,167,255` (resvg and Skia) |
| 2. gradient on a horizontal line | (15,15) | `0,0,255,255`, a solid blue bar | `0,0,0,0`, nothing painted (resvg and CairoSVG) |

1. The colours are shifted because the box includes the curve's control point at y = -90, which isn't on the curve. SVG 1.1 defines the bounding box as the tightest one around the shape. CairoSVG takes the same shortcut as `pkg/svg`, and the doc comment on `path_bbox` does say "control-point bounding box".
2. SVG 1.1 section 7.11: when an element "has no width or height and objectBoundingBox is specified, then the given effect (e.g., a gradient or a filter) will be ignored". Skia paints the line black here. None of the three paints the last stop's colour.

**Cause**

1. `path_bbox` in `pkg/svg/path.blood` adds the control points of each curve. The first patch uses the curve's real extremes.
2. The gradient setup in `pkg/svg/gradient.blood` returns the last stop's colour for an empty box. That rule belongs to `x1 == x2 && y1 == y2`. The second patch paints nothing, except for a gradient with a single stop, which is a solid colour and still paints.

**Tested**

- `blood test pkg/svg`: 79 of 79 with each patch alone. Each new test fails without its source change.
- 500 random documents each, against resvg: 77 were clearly off before and 1 after for the first, 500 before and 0 after for the second.

**Patch 1: tight box for curves**

```diff
--- a/pkg/svg/path.blood
+++ b/pkg/svg/path.blood
@@ -84,23 +84,63 @@
     p.cmds.push(.Close)
 }
 
-/// Computes the control-point bounding box in user space.
+/// Includes the points where one axis of a cubic turns around inside `0 < t < 1`.
+priv fn bbox_cubic_axis(mut b: BBox, x0: f64, y0: f64, x1: f64, y1: f64, x2: f64, y2: f64, x3: f64, y3: f64, use_x: bool) {
+    let (p0, p1, p2, p3) = if use_x { (x0, x1, x2, x3) } else { (y0, y1, y2, y3) }
+    let qa = p3 - 3.0 * p2 + 3.0 * p1 - p0
+    let qb = 2.0 * (p2 - 2.0 * p1 + p0)
+    let qc = p1 - p0
+    let disc = qb * qb - 4.0 * qa * qc
+    if !(disc >= 0.0) { return }
+    // The stable form keeps both roots accurate when `qa` is (near) zero.
+    let r = std.f64.sqrt(disc)
+    let q = -0.5 * (if qb < 0.0 { qb - r } else { qb + r })
+    let ts: [f64; 2] = [q / qa, qc / q]
+    for t in ts {
+        if t > 0.0 && t < 1.0 {
+            let u = 1.0 - t
+            let c0 = u * u * u
+            let c1 = 3.0 * u * u * t
+            let c2 = 3.0 * u * t * t
+            let c3 = t * t * t
+            bbox_include(mut b, c0 * x0 + c1 * x1 + c2 * x2 + c3 * x3, c0 * y0 + c1 * y1 + c2 * y2 + c3 * y3)
+        }
+    }
+}
+
+priv fn bbox_cubic(mut b: BBox, x0: f64, y0: f64, x1: f64, y1: f64, x2: f64, y2: f64, x3: f64, y3: f64) {
+    bbox_include(mut b, x3, y3)
+    bbox_cubic_axis(mut b, x0, y0, x1, y1, x2, y2, x3, y3, true)
+    bbox_cubic_axis(mut b, x0, y0, x1, y1, x2, y2, x3, y3, false)
+}
+
+/// Computes the tight geometry bounding box in user space (curve extrema, not control points).
 pub fn path_bbox(p: PathBuf) -> BBox {
     let b = bbox_empty()
+    let px: f64 = 0.0
+    let py: f64 = 0.0
+    let sx: f64 = 0.0
+    let sy: f64 = 0.0
     for cmd in p.cmds {
         match cmd {
-            .Move { x, y } => bbox_include(mut b, x, y)
-            .Line { x, y } => bbox_include(mut b, x, y)
-            .Quad { cx, cy, x, y } => {
-                bbox_include(mut b, cx, cy)
+            .Move { x, y } => {
                 bbox_include(mut b, x, y)
+                px = x; py = y; sx = x; sy = y
             }
-            .Cubic { c1x, c1y, c2x, c2y, x, y } => {
-                bbox_include(mut b, c1x, c1y)
-                bbox_include(mut b, c2x, c2y)
+            .Line { x, y } => {
                 bbox_include(mut b, x, y)
+                px = x; py = y
+            }
+            .Quad { cx, cy, x, y } => {
+                let k = 2.0 / 3.0
+                bbox_cubic(mut b, px, py, px + k * (cx - px), py + k * (cy - py), x + k * (cx - x), y + k * (cy - y), x, y)
+                px = x; py = y
+            }
+            .Cubic { c1x, c1y, c2x, c2y, x, y } => {
+                bbox_cubic(mut b, px, py, c1x, c1y, c2x, c2y, x, y)
+                px = x; py = y
             }
-            .Close => {}
+            .Close => { px = sx; py = sy }
         }
     }
     b
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,22 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg path_bbox is the box of the curve, not of its control points" {
+    let p = path_buf_new(8)
+    let d = "M0 0C0 40 30 40 30 0"
+    parse_path_d(d, Span { start: 0, end: d.len() }, mut p)
+    let b = path_bbox(p)
+    assert approx(b.min_x, 0.0, 1e-9) && approx(b.max_x, 30.0, 1e-9)
+    assert approx(b.min_y, 0.0, 1e-9) && approx(b.max_y, 30.0, 1e-9)
+    let q = "M0 0Q20 -20 20 20M50 50q10 10 20 0z"
+    parse_path_d(q, Span { start: 0, end: q.len() }, mut p)
+    let c = path_bbox(p)
+    // The first curve turns at t = 1/3; the second one peaks at y = 55.
+    assert approx(c.min_x, 0.0, 1e-9) && approx(c.max_x, 70.0, 1e-9)
+    assert approx(c.min_y, -20.0 / 3.0, 1e-9) && approx(c.max_y, 55.0, 1e-9)
+
+    // The gradient reaches its last stop at the curve's lowest point, y = 30.
+    let doc = "<svg width=\"30\" height=\"40\"><linearGradient id=\"g\" x2=\"0\" y2=\"1\"><stop stop-color=\"#000000\"/><stop offset=\"1\" stop-color=\"#ffffff\"/></linearGradient><path d=\"M0 0C0 40 30 40 30 0\" fill=\"url(#g)\"/></svg>"
+    assert (px_at(render_svg_test(doc, 0, 0, 0)?, 15, 28) & 0xFFu32) >= 235u32
+}
```

**Patch 2: empty box**

```diff
--- a/pkg/svg/gradient.blood
+++ b/pkg/svg/gradient.blood
@@ -234,7 +234,9 @@
                bw <= 1e-12 || bh <= 1e-12 {
                 shader.valid = false
                 shader.degenerate_color = last_col
-                return true
+                // SVG 1.1 7.11: a box with no width or no height has no unit square to map to, so
+                // the gradient is ignored. A single stop is a solid color (13.2.4) and needs no box.
+                return !(bw <= 1e-12 || bh <= 1e-12) || grad.stops.len() == 1
             }
             let obb = Transform { a: bw, b: 0.0, c: 0.0, d: bh, e: bbox.min_x, f: bbox.min_y }
             tf_mul(tf_mul(ctm, obb), grad.transform)
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,13 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg objectBoundingBox gradient on a zero-height box paints nothing unless it has one stop" {
+    let two = "<svg width=\"8\" height=\"4\"><linearGradient id=\"g\"><stop stop-color=\"#ff0000\"/><stop offset=\"1\" stop-color=\"#0000ff\"/></linearGradient><path d=\"M0 2H8\" stroke=\"url(#g)\" stroke-width=\"4\"/></svg>"
+    assert px_at(render_svg_test(two, 0, 0, 0)?, 4, 1) == 0u32
+    let one = "<svg width=\"8\" height=\"4\"><linearGradient id=\"g\"><stop stop-color=\"#ff0000\"/></linearGradient><path d=\"M0 2H8\" stroke=\"url(#g)\" stroke-width=\"4\"/></svg>"
+    assert px_at(render_svg_test(one, 0, 0, 0)?, 4, 1) == 0xFF00_00FFu32
+    // User space needs no box, so the same line keeps its gradient there.
+    let user = "<svg width=\"8\" height=\"4\"><linearGradient id=\"g\" gradientUnits=\"userSpaceOnUse\" x1=\"0\" x2=\"1\"><stop stop-color=\"#ff0000\"/><stop offset=\"1\" stop-color=\"#0000ff\"/></linearGradient><path d=\"M0 2H8\" stroke=\"url(#g)\" stroke-width=\"4\"/></svg>"
+    assert px_at(render_svg_test(user, 0, 0, 0)?, 4, 1) == 0xFFFF_0000u32
+}
```
