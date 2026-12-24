**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<svg x="20" y="20" width="40" height="40" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg></svg>' | ./svgpx
echo "$S"'<symbol id="s" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></symbol><use href="#s" x="10" y="10" width="50" height="50"/></svg>' | ./svgpx
echo "$S"'<svg x="35" y="35" width="10" height="10"><rect x="-99" y="-99" width="300" height="300" fill="red"/></svg></svg>' | ./svgpx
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

| document | `pkg/svg` | expected |
|---|---|---|
| 1. nested `<svg>` | a 10×10 square at the top left; (40,40) is empty | a red 40×40 square at (20,20); (40,40) is red |
| 2. `<symbol>` with a sized `<use>` | a 10×10 square at (10,10); (40,40) is empty | a red 50×50 square; (40,40) is red |
| 3. content larger than its nested `<svg>` | the whole canvas is red | only the 10×10 box is red |

resvg and CairoSVG give the expected result for all three. Skia's SVG module doesn't for 2 and 3. Icon sets built from `<symbol>` and `<use>` come out at the wrong size.

SVG 1.1 sections 5.6 (`use` passes its width and height on), 7.9 (a nested `svg` is a new viewport) and 14.3.3 (content is clipped to it). The README lists `<symbol>`, `<use>`, `viewBox` and `preserveAspectRatio` as supported.

**Cause**

`render_subtree` in `pkg/svg/svg.blood` treats `svg` and `symbol` as plain groups. Nothing below the root applies position, size or `viewBox`, and percentages always use the root viewport.

The patch adds the nested viewport and clips to it as a pixel rectangle. Limits, also noted in the README: clip edges round outwards to whole pixels, and a rotated viewport clips to its bounding box. `overflow="visible"` turns clipping off.

**Tested**

- `blood test pkg/svg`: 80 of 80. Both new tests fail without the source change.
- 500 random documents against resvg: 480 were clearly off (more than 30 pixels) before, 46 after, and none got worse. The leftovers I looked at have a scale transform, where the clip edge rounds.
- A 2000×2000 document with 400 paths renders in the same time as before.

This patch touches the rasteriser and is much larger than the other SVG patches I'm reporting. It applies together with them.

**Patch**

```diff
--- a/pkg/svg/raster.blood
+++ b/pkg/svg/raster.blood
@@ -223,6 +223,15 @@
     priv next: u32,
 }
 
+/// Device pixel rectangle `[x0, x1) x [y0, y1)`.
+@derive(Copy)
+pub struct ClipRect {
+    pub x0: u64,
+    pub y0: u64,
+    pub x1: u64,
+    pub y1: u64,
+}
+
 pub struct RasterScratch {
     priv edges: Vec<Edge>,
     pub heads: Vec<u32>,
@@ -233,6 +242,22 @@
     priv curve_stack: Vec<f64>,
     /// Curve subdivision steps taken since `render_svg_into` last reset it.
     priv curve_steps: u64 = 0,
+    /// Limits fills to this part of the canvas; `min_y`/`max_y` are then relative to its top.
+    priv clip: Option<ClipRect> = .None,
+}
+
+/// The part of `canvas` that fills through `sc` may touch.
+priv fn fill_window(canvas: Canvas, sc: RasterScratch) -> ClipRect {
+    let all = ClipRect { x0: 0, y0: 0, x1: canvas.width, y1: canvas.height }
+    let c = sc.clip ?? all
+    let x1 = std.num.min(c.x1, canvas.width)
+    let y1 = std.num.min(c.y1, canvas.height)
+    ClipRect { x0: std.num.min(c.x0, x1), y0: std.num.min(c.y0, y1), x1, y1 }
+}
+
+/// `tf` relative to the top left pixel of `win`.
+priv fn window_tf(tf: Transform, win: ClipRect) -> Transform {
+    Transform { a: tf.a, b: tf.b, c: tf.c, d: tf.d, e: tf.e - win.x0.to_f64(), f: tf.f - win.y0.to_f64() }
 }
 
 pub fn raster_scratch_new(width: u64, height: u64) -> RasterScratch {
@@ -955,12 +980,11 @@
 @overflow(wrap)
 priv fn raster_fill_solid_rows(
     mut pixels: [u8], mut heads: [u32], mut edges: [Edge], mut active: Vec<u32>, mut delta: [i32],
-    min_y: u64, max_y: u64, w: u64, even_odd: bool, color: u32,
+    min_y: u64, max_y: u64, w: u64, base: u64, row_stride: u64, even_odd: bool, color: u32,
 ) {
     let wf = w.to_i32().to_f32()
     let opaque = (color >> 24u32) == 255u32
-    let row_stride = w << 2u32
-    let row_off = min_y * row_stride
+    let row_off = base + min_y * row_stride
     for y in min_y..max_y {
         let (left_wind, raw_min, rmax_raw) = step_scanline_edges_fast(mut heads, mut edges, mut active, mut delta, y, w, wf)
         let rmin = if left_wind != 0 { 0u64 } else { raw_min }
@@ -998,15 +1022,17 @@
     color: u32,
     mut sc: RasterScratch,
 ) {
-    if (color >> 24) == 0 || path.cmds.len() == 0 || canvas.width == 0 || canvas.height == 0 { return }
-    let w = canvas.width; let h = canvas.height
-    build_edges(path, tf, w, h, mut sc)
+    if (color >> 24) == 0 || path.cmds.len() == 0 { return }
+    let win = fill_window(canvas, sc)
+    let w = win.x1 - win.x0; let h = win.y1 - win.y0
+    if w == 0 || h == 0 { return }
+    build_edges(path, window_tf(tf, win), w, h, mut sc)
     if sc.min_y >= sc.max_y { return }
     let pixels = canvas.pixels.slice_mut(0, canvas.pixels.len())
     let heads = sc.heads.slice_mut(0, h)
     let edges = sc.edges.slice_mut(0, sc.edges.len())
     let delta = sc.delta.slice_mut(0, w + 1)
-    raster_fill_solid_rows(mut pixels, mut heads, mut edges, mut sc.active, mut delta, sc.min_y, sc.max_y, w, rule is .EvenOdd, color)
+    raster_fill_solid_rows(mut pixels, mut heads, mut edges, mut sc.active, mut delta, sc.min_y, sc.max_y, w, (win.y0 * canvas.width + win.x0) << 2u32, canvas.width << 2u32, rule is .EvenOdd, color)
 }
 
 @inline(always)
@@ -1090,13 +1116,12 @@
 @overflow(wrap)
 priv fn raster_fill_gradient_rows(
     mut pixels: [u8], mut heads: [u32], mut edges: [Edge], mut active: Vec<u32>, mut delta: [i32],
-    lut: [u32], min_y: u64, max_y: u64, w: u64, even_odd: bool,
+    lut: [u32], min_y: u64, max_y: u64, w: u64, base: u64, row_stride: u64, even_odd: bool,
     gx: f64, gy: f64, g0: f64, spread: SpreadMethod, all_opaque: bool,
 ) {
     if lut.len < 256 { return }
     let wf = w.to_i32().to_f32()
-    let row_stride = w << 2u32
-    let row_off = min_y * row_stride
+    let row_off = base + min_y * row_stride
     for y in min_y..max_y {
         let (left_wind, raw_min, rmax_raw) = step_scanline_edges_fast(mut heads, mut edges, mut active, mut delta, y, w, wf)
         let rmin = if left_wind != 0 { 0u64 } else { raw_min }
@@ -1143,15 +1168,18 @@
     shader: GradShader, lut: [u32], all_opaque: bool, all_zero: bool, mut sc: RasterScratch,
 ) {
     if !shader.valid { raster_fill_solid(mut canvas, path, tf, rule, shader.degenerate_color, mut sc); return }
-    if all_zero || lut.len < 256 || path.cmds.len() == 0 || canvas.width == 0 || canvas.height == 0 { return }
-    let w = canvas.width; let h = canvas.height
-    build_edges(path, tf, w, h, mut sc)
+    if all_zero || lut.len < 256 || path.cmds.len() == 0 { return }
+    let win = fill_window(canvas, sc)
+    let w = win.x1 - win.x0; let h = win.y1 - win.y0
+    if w == 0 || h == 0 { return }
+    build_edges(path, window_tf(tf, win), w, h, mut sc)
+    let g0 = shader.g0 + shader.gx * win.x0.to_f64() + shader.gy * win.y0.to_f64()
     if sc.min_y >= sc.max_y { return }
     let pixels = canvas.pixels.slice_mut(0, canvas.pixels.len())
     let heads = sc.heads.slice_mut(0, h)
     let edges = sc.edges.slice_mut(0, sc.edges.len())
     let delta = sc.delta.slice_mut(0, w + 1)
-    raster_fill_gradient_rows(mut pixels, mut heads, mut edges, mut sc.active, mut delta, lut[0..256], sc.min_y, sc.max_y, w, rule is .EvenOdd, shader.gx, shader.gy, shader.g0, shader.spread, all_opaque)
+    raster_fill_gradient_rows(mut pixels, mut heads, mut edges, mut sc.active, mut delta, lut[0..256], sc.min_y, sc.max_y, w, (win.y0 * canvas.width + win.x0) << 2u32, canvas.width << 2u32, rule is .EvenOdd, shader.gx, shader.gy, g0, shader.spread, all_opaque)
 }
 
 /// Fills `path` transformed by `tf` with a prepared linear gradient shader.
--- a/pkg/svg/README.md
+++ b/pkg/svg/README.md
@@ -47,7 +47,7 @@
 | **Gradients** | `<linearGradient>` (`userSpaceOnUse`, `objectBoundingBox`, `pad`/`reflect`/`repeat`, `gradientTransform`, `href` inheritance up to 64 hops, `<stop>`) | `<radialGradient>` |
 | **Strokes** | `stroke`, `stroke-opacity`, `stroke-width`, `stroke-linecap` (`butt`, `round`, `square`), `stroke-linejoin` (`miter`, `round`, `bevel`), `stroke-miterlimit` | `stroke-dasharray`, `stroke-dashoffset` |
 | **Styling** | Presentation attributes, inline `style="..."`, `<g>`/`<svg>`/`<a>` inheritance, `display="none"`, `visibility` | `<style>` CSS stylesheets and selectors |
-| **Viewport & Clipping** | `width`/`height` (`px`, `pt`, `pc`, `mm`, `cm`, `in`, `%`), `viewBox`, `preserveAspectRatio`, viewport-bounds raster clipping | `<clipPath>` geometry clipping |
+| **Viewport & Clipping** | `width`/`height` (`px`, `pt`, `pc`, `mm`, `cm`, `in`, `%`), `viewBox`, `preserveAspectRatio`, nested `<svg>` and `<symbol>` viewports, viewport-bounds raster clipping (nested ones to whole pixels, and to the bounding box when rotated or skewed), `overflow` on nested viewports | `<clipPath>` geometry clipping |
 | **Compositing** | Offscreen premultiplied layers for group `opacity` | `<mask>`, `<pattern>`, `<filter>` (blur, drop-shadow, etc.), blend modes |
 | **Reuse & Safety** | `<defs>`, `<symbol>`, `<use href="#...">` / `xlink:href` with cycle/ancestor guard, max depth 16; per-render budgets of 1M element visits, 8M path-command units (covering parsed path commands, attribute counts, and scanned tag/attribute bytes at 1 unit per 64 bytes) and 64M derived path segments (rendering stops there and keeps what is painted); 1,048,576 commands per path and edges per fill; bounded XML 1.0 via `pkg/xml` (XML errors, including duplicate attributes, stop scanning rather than failing) and 2,097,152 events / 4,194,304 attributes per document (`render` / `render_with_background` fail with `Error.LimitExceeded`; `render_svg_into` renders the scanned prefix and skips definitions); 32,768 side / 256 MiB RGBA8 cap; cubic flattener drain | External references, DTD entity expansion (intentionally disabled) |
 | **Text & Media** | — | `<text>` / `<tspan>` / fonts, `<marker>`, `<image>`, animations, scripts |
--- a/pkg/svg/svg.blood
+++ b/pkg/svg/svg.blood
@@ -35,6 +35,16 @@
     pub group_opacity: f64,
     pub in_defs: bool,
     pub pushed_ancestor: bool,
+    /// Size of the nearest viewport in user units, the reference for percentages.
+    pub ref_w: f64,
+    pub ref_h: f64,
+    /// `width`/`height` of the referencing `<use>` (NaN when absent), consumed by its target.
+    pub use_w: f64,
+    pub use_h: f64,
+    /// `overflow` of this element is `visible` or `auto` (not inherited).
+    pub overflow_visible: bool,
+    /// Intersection of the enclosing nested viewports in device pixels.
+    pub clip: Option<ClipRect>,
 }
 
 priv fn default_state() -> RenderState {
@@ -55,6 +65,12 @@
         group_opacity: 1.0,
         in_defs: false,
         pushed_ancestor: false,
+        ref_w: 0.0,
+        ref_h: 0.0,
+        use_w: std.f64.NAN,
+        use_h: std.f64.NAN,
+        overflow_visible: false,
+        clip: .None,
     }
 }
 
@@ -451,6 +467,9 @@
                 st.display_none = false
             }
         },
+        8u64 => if span_eq(data, key, "overflow") {
+            st.overflow_visible = span_eq_ascii_lower(data, v, "visible") || span_eq_ascii_lower(data, v, "auto")
+        },
         9u64 => if span_eq(data, key, "fill-rule") {
             if span_eq_ascii_lower(data, v, "evenodd") { st.fill_rule = .EvenOdd }
             else if span_eq_ascii_lower(data, v, "nonzero") { st.fill_rule = .NonZero }
@@ -869,6 +888,8 @@
     let rule: FillRule = if is_fill { st.fill_rule } else { FillRule.NonZero }
     let track = ctx.layers.len() > 0
     if track { ctx.raster_sc.min_y = canvas.height; ctx.raster_sc.max_y = 0 }
+    ctx.raster_sc.clip = st.clip
+    defer { ctx.raster_sc.clip = .None }
     match paint {
         .None => {}
         .Color(c) => paint_solid(mut canvas, mut ctx, st.transform, rule, pack_premul(c, op), is_fill)
@@ -886,8 +907,9 @@
         }
     }
     if track && ctx.raster_sc.min_y < ctx.raster_sc.max_y {
-        if ctx.raster_sc.min_y < ctx.dirty_min { ctx.dirty_min = ctx.raster_sc.min_y }
-        if ctx.raster_sc.max_y > ctx.dirty_max { ctx.dirty_max = ctx.raster_sc.max_y }
+        let top = if st.clip is .Some(c) { c.y0 } else { 0u64 }
+        ctx.dirty_min = std.num.min(ctx.dirty_min, top + ctx.raster_sc.min_y)
+        ctx.dirty_max = std.num.max(ctx.dirty_max, top + ctx.raster_sc.max_y)
     }
 }
 
@@ -1094,6 +1116,58 @@
     }
 }
 
+/// `vp` with percentages resolved against the nearest enclosing viewport.
+priv fn local_viewport(vp: Viewport, st: RenderState) -> Viewport {
+    Viewport { width: vp.width, height: vp.height, root_tf: vp.root_tf, ref_w: st.ref_w, ref_h: st.ref_h }
+}
+
+/// `clip` intersected with the device bounds of the rectangle `x y w h`, rounded outwards to whole
+/// pixels. The bounds equal the rectangle unless `tf` rotates or skews.
+priv fn clip_to_rect(clip: Option<ClipRect>, tf: Transform, x: f64, y: f64, w: f64, h: f64, vp: Viewport) -> Option<ClipRect> {
+    let b = bbox_empty()
+    let corners: [Pt; 4] = [tf.apply(x, y), tf.apply(x + w, y), tf.apply(x, y + h), tf.apply(x + w, y + h)]
+    for p in corners {
+        if !p.x.is_finite() || !p.y.is_finite() { return clip }
+        bbox_include(mut b, p.x, p.y)
+    }
+    let old = clip ?? ClipRect { x0: 0, y0: 0, x1: vp.width, y1: vp.height }
+    // The slack keeps an edge that rounding error moved off a pixel boundary on it.
+    let x0 = std.num.max(old.x0, clamp_f64(std.f64.floor(b.min_x + 1e-6), 0.0, vp.width.to_f64()).to_u64())
+    let y0 = std.num.max(old.y0, clamp_f64(std.f64.floor(b.min_y + 1e-6), 0.0, vp.height.to_f64()).to_u64())
+    let x1 = std.num.min(old.x1, clamp_f64(std.f64.ceil(b.max_x - 1e-6), 0.0, vp.width.to_f64()).to_u64())
+    let y1 = std.num.min(old.y1, clamp_f64(std.f64.ceil(b.max_y - 1e-6), 0.0, vp.height.to_f64()).to_u64())
+    .Some(ClipRect { x0: std.num.min(x0, x1), y0: std.num.min(y0, y1), x1, y1 })
+}
+
+/// Establishes the viewport of a nested `<svg>` or a `<symbol>` instance: its position, its size
+/// (overridden by the `width`/`height` of the referencing `<use>`), its clip and its `viewBox`.
+priv fn enter_viewport(data: [u8], attrs: [XmlAttr], use_w: f64, use_h: f64, vp: Viewport, mut st: RenderState) {
+    let x = attr_len(data, attrs, "x", st.ref_w, 0.0)
+    let y = attr_len(data, attrs, "y", st.ref_h, 0.0)
+    let w = if use_w.is_finite() { use_w } else { attr_len(data, attrs, "width", st.ref_w, st.ref_w) }
+    let h = if use_h.is_finite() { use_h } else { attr_len(data, attrs, "height", st.ref_h, st.ref_h) }
+    if !(w > 0.0) || !(h > 0.0) {
+        st.display_none = true
+        return
+    }
+    if !st.overflow_visible { st.clip = clip_to_rect(st.clip, st.transform, x, y, w, h, vp) }
+    let tf = tf_translate(x, y)
+    st.ref_w = w
+    st.ref_h = h
+    if find_attr(data, attrs, "viewBox") is .Some(vbs) {
+        if parse_viewbox(data, vbs) is .Some(vb) {
+            let par = find_attr(data, attrs, "preserveAspectRatio")
+            if vb.2 > 0.0 && vb.3 > 0.0 {
+                tf = tf_mul(tf, compute_viewbox_tf(data, par, vb.0, vb.1, vb.2, vb.3, w, h))
+                st.ref_w = vb.2
+                st.ref_h = vb.3
+            }
+        }
+    }
+    let composed = tf_mul(st.transform, tf)
+    if composed.is_finite() { st.transform = composed }
+}
+
 priv fn render_subtree(
     data: [u8],
     events: [XmlEvent],
@@ -1129,22 +1203,31 @@
                 let st = ctx.state_stack[ctx.state_stack.len() - 1].clone()
                 st.group_opacity = 1.0
                 st.pushed_ancestor = false
+                let use_w = st.use_w
+                let use_h = st.use_h
+                st.use_w = std.f64.NAN
+                st.use_h = std.f64.NAN
+                st.overflow_visible = false
                 if single_element && rel_depth == 0 {
                     st.in_defs = false
                 }
                 if is_non_rendered_container(data, tag) && !(single_element && rel_depth == 0 && span_eq(data, tag, "symbol")) {
                     st.in_defs = true
                 }
-                apply_element_attrs(data, attrs, vp.ref_w, vp.ref_h, mut st, mut ctx.styles, mut ctx.entity_buf, mut ctx.path_commands)
+                apply_element_attrs(data, attrs, st.ref_w, st.ref_h, mut st, mut ctx.styles, mut ctx.entity_buf, mut ctx.path_commands)
                 if ctx.path_commands > MAX_TOTAL_PATH_COMMANDS { break }
                 let elem_op = st.group_opacity
+                let is_use_target = single_element && rel_depth == 0
+                if span_eq(data, tag, "svg") || (is_use_target && span_eq(data, tag, "symbol")) {
+                    enter_viewport(data, attrs, use_w, use_h, vp, mut st)
+                }
 
                 // `visibility` is inherited and overridable by descendants (unlike `display: none` or `opacity: 0`),
                 // so `<use>` still expands its referenced subtree while individual shapes check `st.visible`.
                 if !st.in_defs && !st.display_none && elem_op > 1e-6 {
                     if span_eq(data, tag, "use") {
-                        let ux = attr_len(data, attrs, "x", vp.ref_w, 0.0)
-                        let uy = attr_len(data, attrs, "y", vp.ref_h, 0.0)
+                        let ux = attr_len(data, attrs, "x", st.ref_w, 0.0)
+                        let uy = attr_len(data, attrs, "y", st.ref_h, 0.0)
                         if parse_local_href(data, attrs) is .Some(target_id) {
                             if find_id_start(data, ctx.ids.view_of(), ctx.id_index.view_of(), target_id) is .Some(tpos) {
                                 if tpos != ev_idx && !ancestor_contains(ctx, tpos) {
@@ -1154,6 +1237,8 @@
                                         if composed.is_finite() { use_st.transform = composed }
                                     }
                                     use_st.group_opacity = 1.0
+                                    use_st.use_w = attr_len(data, attrs, "width", st.ref_w, std.f64.NAN)
+                                    use_st.use_h = attr_len(data, attrs, "height", st.ref_h, std.f64.NAN)
                                     let use_layered = push_opacity_layer(elem_op, mut use_st, mut canvas, mut ctx)
                                     let pushed_use = if find_attr(data, attrs, "id") is .Some(id) { !id.is_empty() } else { false }
                                     if pushed_use { ancestor_push(mut ctx, ev_idx) }
@@ -1168,7 +1253,7 @@
                                 }
                             }
                         }
-                    } else if st.visible && build_shape_into(data, tag, attrs, vp, mut ctx.path, mut ctx.entity_buf) {
+                    } else if st.visible && build_shape_into(data, tag, attrs, local_viewport(vp, st), mut ctx.path, mut ctx.entity_buf) {
                         if !charge_path_commands(mut ctx.path_commands, ctx.path.cmds.len()) { break }
                         if !ctx.path.is_empty() {
                             let has_fill = !(st.fill is .None)
@@ -1327,6 +1412,8 @@
                     let attrs = event_attrs[attr_start..attr_start + attr_count]
                     let root = default_state()
                     root.transform = vp.root_tf
+                    root.ref_w = vp.ref_w
+                    root.ref_h = vp.ref_h
                     apply_element_attrs(data, attrs, vp.ref_w, vp.ref_h, mut root, mut ctx.styles, mut ctx.entity_buf, mut ctx.path_commands)
                     let root_op = root.group_opacity
                     if !root.display_none && root_op > 1e-6 && ctx.path_commands <= MAX_TOTAL_PATH_COMMANDS {
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,58 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg nested svg and symbol establish a viewport: position, size, viewBox and percentages" {
+    let red = "<rect width=\"10\" height=\"10\" fill=\"#ff0000\"/>"
+    // Each document paints exactly the pixels [2, 6) x [2, 6) of an 8x8 canvas.
+    let docs: [str; 8] = [
+        "<svg x=\"2\" y=\"2\" width=\"4\" height=\"4\" viewBox=\"0 0 10 10\">$red</svg>",
+        "<svg x=\"25%\" y=\"25%\" width=\"50%\" height=\"50%\"><rect width=\"100%\" height=\"100%\" fill=\"#ff0000\"/></svg>",
+        "<symbol id=\"s\" viewBox=\"0 0 10 10\">$red</symbol><use href=\"#s\" x=\"2\" y=\"2\" width=\"4\" height=\"4\"/>",
+        "<symbol id=\"s\" viewBox=\"0 0 10 10\" width=\"4\" height=\"4\">$red</symbol><use href=\"#s\" x=\"2\" y=\"2\"/>",
+        "<defs><svg id=\"s\" width=\"1\" height=\"1\" viewBox=\"0 0 10 10\">$red</svg></defs><use href=\"#s\" x=\"2\" y=\"2\" width=\"4\" height=\"4\"/>",
+        // Clipped to the viewport on every side.
+        "<svg x=\"2\" y=\"2\" width=\"4\" height=\"4\"><rect x=\"-9\" y=\"-9\" width=\"99\" height=\"99\" fill=\"#ff0000\"/></svg>",
+        "<svg x=\"2\" y=\"2\" width=\"4\" height=\"4\"><svg x=\"-2\" y=\"-2\" overflow=\"visible\"><rect width=\"9\" height=\"9\" fill=\"#ff0000\"/></svg></svg>",
+        "<g opacity=\"0.99999\"><svg x=\"2\" width=\"4\" height=\"6\"><svg y=\"2\"><rect x=\"-9\" y=\"-9\" width=\"99\" height=\"99\" fill=\"#ff0000\"/></svg></svg></g>",
+    ]
+    for body in docs {
+        let pic = render_svg_test("<svg width=\"8\" height=\"8\">$body</svg>", 0, 0, 0)?
+        for y in 0u64..8u64 {
+            for x in 0u64..8u64 {
+                let inside = x >= 2 && x < 6 && y >= 2 && y < 6
+                assert px_at(pic, x, y) == (if inside { 0xFF00_00FFu32 } else { 0u32 })
+            }
+        }
+    }
+}
+
+test "svg nested viewport clip: overflow, group opacity, gradients and empty viewports" {
+    let big = "<rect x=\"-9\" y=\"-9\" width=\"99\" height=\"99\" fill=\"#ff0000\"/>"
+    let shown = render_svg_test("<svg width=\"8\" height=\"8\"><svg x=\"2\" y=\"2\" width=\"4\" height=\"4\" style=\"overflow:visible\">$big</svg></svg>", 0, 0, 0)?
+    assert px_at(shown, 0, 0) == 0xFF00_00FFu32 && px_at(shown, 7, 7) == 0xFF00_00FFu32
+
+    // The offscreen layer of the group composites the clipped rows, wherever they are.
+    let faded = render_svg_test("<svg width=\"8\" height=\"8\"><g opacity=\"0.5\"><svg x=\"2\" y=\"5\" width=\"4\" height=\"3\">$big</svg></g></svg>", 0, 0, 0)?
+    assert px_at(faded, 3, 4) == 0u32
+    assert px_at(faded, 3, 5) == 0x8000_0080u32 && px_at(faded, 5, 7) == 0x8000_0080u32
+    assert px_at(faded, 6, 7) == 0u32
+
+    // A clipped gradient keeps its colors: the same shape with and without the clip.
+    let grad = "<linearGradient id=\"g\" x2=\"1\" y2=\"1\"><stop stop-color=\"#000000\"/><stop offset=\"1\" stop-color=\"#ffffff\"/></linearGradient>"
+    let shape = "<rect width=\"32\" height=\"32\" fill=\"url(#g)\"/>"
+    let whole = render_svg_test("<svg width=\"32\" height=\"32\">$grad$shape</svg>", 0, 0, 0)?
+    let part = render_svg_test("<svg width=\"32\" height=\"32\">$grad<svg x=\"5\" y=\"7\" width=\"20\" height=\"11\"><svg x=\"-5\" y=\"-7\" overflow=\"visible\">$shape</svg></svg></svg>", 0, 0, 0)?
+    for y in 0u64..32u64 {
+        for x in 0u64..32u64 {
+            let inside = x >= 5 && x < 25 && y >= 7 && y < 18
+            assert px_at(part, x, y) == (if inside { px_at(whole, x, y) } else { 0u32 })
+        }
+    }
+
+    let empty: [str; 3] = ["width=\"0\"", "x=\"50\"", "x=\"-50\" width=\"9\""]
+    for a in empty {
+        let none = render_svg_test("<svg width=\"8\" height=\"8\"><svg $a>$big</svg></svg>", 0, 0, 0)?
+        assert px_at(none, 0, 0) == 0u32 && px_at(none, 7, 7) == 0u32
+    }
+}
```
