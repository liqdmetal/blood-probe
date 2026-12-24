Good call: this found a real gap. With this patch and the one from #3371 together, the first two forms agree on the *outer* width. The black-to-white gradient in a 40×40 nested `<svg>` with `viewBox="0 0 10 10"`, halfway across, on `dev` 06bc8114:

| `x2` | #3371 + #3372 | plus the patch below | resvg, CairoSVG |
|---|---|---|---|
| omitted | 13 | 131 | 131 |
| `100%` | 13 | 131 | 131 |
| `10` | 131 | 131 | 131 |

It is the same with the gradient defined outside the nested `<svg>`.

**Cause:** gradient percentages became user units while the definitions were read, before it was known which viewport the painted shape is in. One gradient can also be used in several viewports.

**Fix:** percentages stay fractions, and `href` passes on that they are percentages. They are resolved at paint time, against the viewport of the painted element. That also removes the conversion code in `parse_grad_elem` and in the `href` handling.

- `blood test pkg/svg`: 82 of 82 with the three patches. The new test fails without this one. With all the SVG patches from #3371 to #3376 as well, 87 of 87.
- 1,200 random gradients in nested `<svg>` elements, with mixed units, percentages and `href`, against resvg: 635 were wrong before, 0 after.
- For `<symbol>`, resvg measures percentages against a different box, so some of those differ from it, before and after. CairoSVG agrees with the patch on most of them.

Apply this after the patches from #3372 and #3371.

```diff
--- a/pkg/svg/gradient.blood
+++ b/pkg/svg/gradient.blood
@@ -43,9 +43,10 @@
     priv lut_op_bits: u64,
     priv lut_all_opaque: bool,
     priv lut_all_zero: bool,
+    /// Bits 1, 2, 4, 8: `x1`, `y1`, `x2`, `y2` are fractions of the viewport (a percentage, or the
+    /// `100%` default of `x2`). In user space they resolve at paint time, against the viewport of
+    /// the painted element.
     priv pct_mask: u8,
-    priv ref_w: f64,
-    priv ref_h: f64,
 }
 
 pub fn linear_gradient_new(id: Span) -> LinearGradient {
@@ -71,9 +72,7 @@
         lut_op_bits: 0,
         lut_all_opaque: false,
         lut_all_zero: true,
-        pct_mask: 0u8,
-        ref_w: 0.0,
-        ref_h: 0.0,
+        pct_mask: 4u8,
     }
 }
 
@@ -203,13 +202,13 @@
     if grad.stops.len() == 0 { shader.valid = false; return false }
     let (ao, az) = bake_grad_lut(grad.stops.view_of(), opacity, mut shader.lut)
     shader.all_opaque = ao; shader.all_zero = az
-    prepare_grad_geom(grad, ctm, bbox, shader.lut[255], mut shader)
+    prepare_grad_geom(grad, ctm, bbox, 1.0, 1.0, shader.lut[255], mut shader)
 }
 
 /// Resolves `grad` via a per-gradient cached LUT keyed on `opacity.to_bits()`; `render_svg_into`
 /// rebuilds `ctx.gradients` per render and `pub fn prepare_linear_gradient` always re-bakes.
 priv fn prepare_linear_gradient_for(
-    mut grad: LinearGradient, ctm: Transform, bbox: BBox, opacity: f64, mut shader: GradShader,
+    mut grad: LinearGradient, ctm: Transform, bbox: BBox, ref_w: f64, ref_h: f64, opacity: f64, mut shader: GradShader,
 ) -> bool {
     if grad.stops.len() == 0 { shader.valid = false; return false }
     let op_bits = opacity.to_bits()
@@ -217,10 +216,12 @@
         let (ao, az) = bake_grad_lut(grad.stops.view_of(), opacity, mut grad.lut)
         grad.lut_op_bits = op_bits; grad.lut_all_opaque = ao; grad.lut_all_zero = az
     }
-    prepare_grad_geom(grad, ctm, bbox, grad.lut[255], mut shader)
+    prepare_grad_geom(grad, ctm, bbox, ref_w, ref_h, grad.lut[255], mut shader)
 }
 
-priv fn prepare_grad_geom(grad: LinearGradient, ctm: Transform, bbox: BBox, last_col: u32, mut shader: GradShader) -> bool {
+priv fn prepare_grad_geom(
+    grad: LinearGradient, ctm: Transform, bbox: BBox, ref_w: f64, ref_h: f64, last_col: u32, mut shader: GradShader,
+) -> bool {
     let gtf = match grad.units {
         .UserSpaceOnUse => tf_mul(ctm, grad.transform)
         .ObjectBoundingBox => {
@@ -245,8 +246,13 @@
         shader.degenerate_color = last_col
         return true
     }
-    let dx = grad.x2 - grad.x1
-    let dy = grad.y2 - grad.y1
+    let pm = if grad.units is .UserSpaceOnUse { grad.pct_mask } else { 0u8 }
+    let x1 = if (pm & 1u8) != 0u8 { grad.x1 * ref_w } else { grad.x1 }
+    let y1 = if (pm & 2u8) != 0u8 { grad.y1 * ref_h } else { grad.y1 }
+    let x2 = if (pm & 4u8) != 0u8 { grad.x2 * ref_w } else { grad.x2 }
+    let y2 = if (pm & 8u8) != 0u8 { grad.y2 * ref_h } else { grad.y2 }
+    let dx = x2 - x1
+    let dy = y2 - y1
     let len2 = dx * dx + dy * dy
     if !len2.is_finite() || len2 <= 1e-18 {
         shader.valid = false
@@ -261,7 +267,7 @@
     let inv_len2 = 1.0 / len2
     let gx = (inv.a * dx + inv.b * dy) * inv_len2
     let gy = (inv.c * dx + inv.d * dy) * inv_len2
-    let g0 = ((inv.e - grad.x1) * dx + (inv.f - grad.y1) * dy) * inv_len2
+    let g0 = ((inv.e - x1) * dx + (inv.f - y1) * dy) * inv_len2
     if !gx.is_finite() || !gy.is_finite() || !g0.is_finite() ||
        std.f64.abs(gx) > 1e100 || std.f64.abs(gy) > 1e100 || std.f64.abs(g0) > 1e100 {
         shader.valid = false
--- a/pkg/svg/svg.blood
+++ b/pkg/svg/svg.blood
@@ -553,27 +553,22 @@
     if inherited_none { st.display_none = true }
 }
 
-priv fn parse_grad_coord(data: [u8], raw: Span, units: GradUnits, ref_len: f64, fallback: f64) -> f64 {
+/// A gradient coordinate, a percentage as a fraction. NaN if `raw` is not a length.
+priv fn parse_grad_coord(data: [u8], raw: Span) -> f64 {
     let s = trim_span(data, raw)
-    let .Some(pair) = parse_f64_at(data, s.start, s.end) else { return fallback }
+    let .Some(pair) = parse_f64_at(data, s.start, s.end) else { return std.f64.NAN }
     let v = pair.0
     if pair.1 < s.end && data[pair.1] == '%' {
-        if pair.1 + 1 != s.end { return fallback }
-        let res = match units {
-            .ObjectBoundingBox => v * 0.01
-            .UserSpaceOnUse => v * 0.01 * ref_len
-        }
-        if res.is_finite() { res } else { fallback }
+        if pair.1 + 1 != s.end { return std.f64.NAN }
+        v * 0.01
     } else {
-        parse_length(data, s, ref_len, fallback)
+        parse_length(data, s, 0.0, std.f64.NAN)
     }
 }
 
-priv fn parse_grad_elem(data: [u8], attrs: [XmlAttr], vp: Viewport, mut entity_buf: std.bytes.Bytes) -> LinearGradient {
+priv fn parse_grad_elem(data: [u8], attrs: [XmlAttr], mut entity_buf: std.bytes.Bytes) -> LinearGradient {
     let id = find_attr(data, attrs, "id") ?? span_empty()
     let g = linear_gradient_new(id)
-    g.ref_w = vp.ref_w
-    g.ref_h = vp.ref_h
     if find_attr(data, attrs, "gradientUnits") is .Some(us) {
         let tu = trim_span(data, us)
         if span_eq(data, tu, "userSpaceOnUse") { g.units = .UserSpaceOnUse; g.has_units = true }
@@ -585,27 +580,25 @@
         else if span_eq(data, ts, "reflect") { g.spread = .Reflect; g.has_spread = true }
         else if span_eq(data, ts, "repeat") { g.spread = .Repeat; g.has_spread = true }
     }
-    // `x2` defaults to 100%, which in user space is the viewport width.
-    if g.units is .UserSpaceOnUse { g.x2 = vp.ref_w }
     if find_attr(data, attrs, "x1") is .Some(s) {
         let st_s = trim_span(data, s)
-        let v = parse_grad_coord(data, s, g.units, vp.ref_w, std.f64.NAN)
-        if v.is_finite() { g.x1 = v; g.has_x1 = true; if !g.has_units && st_s.end > st_s.start && data[st_s.end - 1u64] == '%' { g.pct_mask |= 1u8 } }
+        let v = parse_grad_coord(data, s)
+        if v.is_finite() { g.x1 = v; g.has_x1 = true; g.pct_mask = (g.pct_mask & 14u8) | (if data[st_s.end - 1u64] == '%' { 1u8 } else { 0u8 }) }
     }
     if find_attr(data, attrs, "y1") is .Some(s) {
         let st_s = trim_span(data, s)
-        let v = parse_grad_coord(data, s, g.units, vp.ref_h, std.f64.NAN)
-        if v.is_finite() { g.y1 = v; g.has_y1 = true; if !g.has_units && st_s.end > st_s.start && data[st_s.end - 1u64] == '%' { g.pct_mask |= 2u8 } }
+        let v = parse_grad_coord(data, s)
+        if v.is_finite() { g.y1 = v; g.has_y1 = true; g.pct_mask = (g.pct_mask & 13u8) | (if data[st_s.end - 1u64] == '%' { 2u8 } else { 0u8 }) }
     }
     if find_attr(data, attrs, "x2") is .Some(s) {
         let st_s = trim_span(data, s)
-        let v = parse_grad_coord(data, s, g.units, vp.ref_w, std.f64.NAN)
-        if v.is_finite() { g.x2 = v; g.has_x2 = true; if !g.has_units && st_s.end > st_s.start && data[st_s.end - 1u64] == '%' { g.pct_mask |= 4u8 } }
+        let v = parse_grad_coord(data, s)
+        if v.is_finite() { g.x2 = v; g.has_x2 = true; g.pct_mask = (g.pct_mask & 11u8) | (if data[st_s.end - 1u64] == '%' { 4u8 } else { 0u8 }) }
     }
     if find_attr(data, attrs, "y2") is .Some(s) {
         let st_s = trim_span(data, s)
-        let v = parse_grad_coord(data, s, g.units, vp.ref_h, std.f64.NAN)
-        if v.is_finite() { g.y2 = v; g.has_y2 = true; if !g.has_units && st_s.end > st_s.start && data[st_s.end - 1u64] == '%' { g.pct_mask |= 8u8 } }
+        let v = parse_grad_coord(data, s)
+        if v.is_finite() { g.y2 = v; g.has_y2 = true; g.pct_mask = (g.pct_mask & 7u8) | (if data[st_s.end - 1u64] == '%' { 8u8 } else { 0u8 }) }
     }
     if find_attr(data, attrs, "gradientTransform") is .Some(s) {
         g.transform = parse_transform_attr_into(data, s, mut entity_buf); g.has_transform = true
@@ -671,7 +664,7 @@
                     }
                 }
                 if span_eq(data, ln, "linearGradient") {
-                    let g = parse_grad_elem(data, attrs, vp, mut ctx.entity_buf)
+                    let g = parse_grad_elem(data, attrs, mut ctx.entity_buf)
                     ctx.gradients.push(move g)
                     if !self_close {
                         active_grad = .Some(ctx.gradients.len() - 1)
@@ -827,21 +820,12 @@
                 if !grads[c].has_units && grads[ti].has_units {
                     grads[c].units = grads[ti].units
                     grads[c].has_units = true
-                    if grads[c].units is .UserSpaceOnUse && !grads[c].has_x2 { grads[c].x2 = grads[c].ref_w }
-                    if grads[c].units is .UserSpaceOnUse && grads[c].pct_mask != 0u8 {
-                        let pm = grads[c].pct_mask
-                        if (pm & 1u8) != 0u8 { grads[c].x1 *= grads[c].ref_w }
-                        if (pm & 2u8) != 0u8 { grads[c].y1 *= grads[c].ref_h }
-                        if (pm & 4u8) != 0u8 { grads[c].x2 *= grads[c].ref_w }
-                        if (pm & 8u8) != 0u8 { grads[c].y2 *= grads[c].ref_h }
-                        grads[c].pct_mask = 0u8
-                    }
                 }
                 if !grads[c].has_spread && grads[ti].has_spread { grads[c].spread = grads[ti].spread; grads[c].has_spread = true }
-                if !grads[c].has_x1 && grads[ti].has_x1 { grads[c].x1 = grads[ti].x1; grads[c].has_x1 = true }
-                if !grads[c].has_y1 && grads[ti].has_y1 { grads[c].y1 = grads[ti].y1; grads[c].has_y1 = true }
-                if !grads[c].has_x2 && grads[ti].has_x2 { grads[c].x2 = grads[ti].x2; grads[c].has_x2 = true }
-                if !grads[c].has_y2 && grads[ti].has_y2 { grads[c].y2 = grads[ti].y2; grads[c].has_y2 = true }
+                if !grads[c].has_x1 && grads[ti].has_x1 { grads[c].x1 = grads[ti].x1; grads[c].has_x1 = true; grads[c].pct_mask = (grads[c].pct_mask & 14u8) | (grads[ti].pct_mask & 1u8) }
+                if !grads[c].has_y1 && grads[ti].has_y1 { grads[c].y1 = grads[ti].y1; grads[c].has_y1 = true; grads[c].pct_mask = (grads[c].pct_mask & 13u8) | (grads[ti].pct_mask & 2u8) }
+                if !grads[c].has_x2 && grads[ti].has_x2 { grads[c].x2 = grads[ti].x2; grads[c].has_x2 = true; grads[c].pct_mask = (grads[c].pct_mask & 11u8) | (grads[ti].pct_mask & 4u8) }
+                if !grads[c].has_y2 && grads[ti].has_y2 { grads[c].y2 = grads[ti].y2; grads[c].has_y2 = true; grads[c].pct_mask = (grads[c].pct_mask & 7u8) | (grads[ti].pct_mask & 8u8) }
                 if !grads[c].has_transform && grads[ti].has_transform {
                     grads[c].transform = grads[ti].transform; grads[c].has_transform = true
                 }
@@ -900,7 +884,7 @@
         .Url(id) => {
             let .Some(gi) = find_grad_index(data, ctx.gradients.view_of(), ctx.grad_index.view_of(), id) else { return }
             let bbox = if ctx.gradients[gi].units is .ObjectBoundingBox { path_bbox(ctx.path) } else { bbox_empty() }
-            if prepare_linear_gradient_for(mut ctx.gradients[gi], st.transform, bbox, op, mut ctx.shader) {
+            if prepare_linear_gradient_for(mut ctx.gradients[gi], st.transform, bbox, st.ref_w, st.ref_h, op, mut ctx.shader) {
                 let lut = ctx.gradients[gi].lut.view_of()
                 let ao = ctx.gradients[gi].lut_all_opaque
                 let az = ctx.gradients[gi].lut_all_zero
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1455,3 +1455,31 @@
         assert px_at(none, 0, 0) == 0u32 && px_at(none, 7, 7) == 0u32
     }
 }
+
+test "svg gradient percentages and the x2 default follow the viewport of the painted element" {
+    let stops = "<stop stop-color=\"#000000\"/><stop offset=\"1\" stop-color=\"#ffffff\"/>"
+    let user = "gradientUnits=\"userSpaceOnUse\""
+    let rect = "<rect width=\"10\" height=\"10\" fill=\"url(#g)\"/>"
+    let defs: [str; 6] = [
+        "<linearGradient id=\"g\" $user x2=\"10\">$stops</linearGradient>",
+        "<linearGradient id=\"g\" $user>$stops</linearGradient>",
+        "<linearGradient id=\"g\" $user x2=\"100%\">$stops</linearGradient>",
+        // Units, the percentage, or both come from the template.
+        "<linearGradient id=\"t\" $user>$stops</linearGradient><linearGradient id=\"g\" x2=\"100%\" href=\"#t\"/>",
+        "<linearGradient id=\"t\" x2=\"100%\">$stops</linearGradient><linearGradient id=\"g\" $user href=\"#t\"/>",
+        "<linearGradient id=\"t\" $user x2=\"100%\">$stops</linearGradient><linearGradient id=\"g\" href=\"#t\"/>",
+    ]
+    let want = render_svg_test("<svg width=\"40\" height=\"40\"><svg viewBox=\"0 0 10 10\">${defs[0]}$rect</svg></svg>", 0, 0, 0)?
+    assert px_at(want, 0, 0) != px_at(want, 20, 0)
+    for d in defs {
+        for doc in ["<svg viewBox=\"0 0 10 10\">$d$rect</svg>", "$d<svg viewBox=\"0 0 10 10\">$rect</svg>"] {
+            let got = render_svg_test("<svg width=\"40\" height=\"40\">$doc</svg>", 0, 0, 0)?
+            for x in 0u64..40u64 { assert px_at(got, x, 5) == px_at(want, x, 5) }
+        }
+    }
+    // One gradient, two viewports: each shape gets its own ramp.
+    let both = render_svg_test("<svg width=\"80\" height=\"40\">${defs[1]}<svg width=\"40\" height=\"40\" viewBox=\"0 0 10 10\">$rect</svg><rect y=\"20\" width=\"80\" height=\"20\" fill=\"url(#g)\"/></svg>", 0, 0, 0)?
+    assert px_at(both, 20, 5) == px_at(want, 20, 5)
+    let outer = render_svg_test("<svg width=\"80\" height=\"40\"><linearGradient id=\"g\" $user x2=\"80\">$stops</linearGradient><rect y=\"20\" width=\"80\" height=\"20\" fill=\"url(#g)\"/></svg>", 0, 0, 0)?
+    for x in 0u64..80u64 { assert px_at(both, x, 30) == px_at(outer, x, 30) }
+}
```
