**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<g color="lime"><linearGradient id="g"><stop stop-color="currentColor"/></linearGradient></g><rect width="30" height="30" fill="url(#g)"/></svg>' | ./svgpx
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
- Expected: lime. Pixel (15,15) is `0,255,0,255` in resvg and CairoSVG.
- Actual: black, `0,0,0,255`. It is the same with `color` on the gradient or on the stop itself.

SVG 1.1 section 13.2.4 lists `currentColor` as a value of `stop-color`, and the README lists it as supported without an exception for stops. Skia paints black here too.

**Cause**

`parse_grad_stop` in `pkg/svg/svg.blood` calls `parse_color`, which doesn't know `currentColor`, so the black default stays. `index_definitions`, which reads the stops, doesn't track the inherited `color` either. The patch tracks it during that existing pass and uses the stop's own colour, not the colour of the shape being painted.

**Tested**

- `blood test pkg/svg`: 79 of 79. The new test covers 9 documents and fails without the source change.
- 326 random documents against resvg: 318 were clearly off before, 0 after.

**Patch**

```diff
--- a/pkg/svg/svg.blood
+++ b/pkg/svg/svg.blood
@@ -595,7 +595,25 @@
     g
 }
 
-priv fn parse_grad_stop(data: [u8], attrs: [XmlAttr], mut styles: Vec<XmlAttr>) -> GradStop {
+/// The `color` property of an element whose parent computes to `inherited`.
+priv fn element_color(data: [u8], attrs: [XmlAttr], inherited: Rgba8, mut styles: Vec<XmlAttr>) -> Rgba8 {
+    let col = inherited
+    if find_attr(data, attrs, "color") is .Some(v) { col = parse_color(data, v) ?? col }
+    if find_attr(data, attrs, "style") is .Some(s) {
+        parse_style_into(data, s, mut styles)
+        for d in styles {
+            if span_eq(data, d.name, "color") { col = parse_color(data, d.val) ?? col }
+        }
+    }
+    col
+}
+
+/// Parses a `stop-color` value; `currentColor` is the stop's own `color`.
+priv fn parse_stop_color(data: [u8], val: Span, current: Rgba8) -> Option<Rgba8> {
+    if span_eq_ascii_lower(data, trim_span(data, val), "currentcolor") { .Some(current) } else { parse_color(data, val) }
+}
+
+priv fn parse_grad_stop(data: [u8], attrs: [XmlAttr], current: Rgba8, mut styles: Vec<XmlAttr>) -> GradStop {
     let off = 0.0
     let col = rgba_black()
     let op = 1.0
@@ -611,7 +629,7 @@
                 off = clamp_f64(v, 0.0, 1.0)
             }
         } else if span_eq(data, k, "stop-color") {
-            if parse_color(data, a.val) is .Some(c) { col = c }
+            if parse_stop_color(data, a.val, current) is .Some(c) { col = c }
         } else if span_eq(data, k, "stop-opacity") {
             op = clamp_f64(parse_f64_span(data, a.val, op), 0.0, 1.0)
         } else if span_eq(data, k, "style") {
@@ -623,7 +641,7 @@
         parse_style_into(data, style_span, mut styles)
         for d in styles {
             if span_eq(data, d.name, "stop-color") {
-                if parse_color(data, d.val) is .Some(c) { col = c }
+                if parse_stop_color(data, d.val, current) is .Some(c) { col = c }
             } else if span_eq(data, d.name, "stop-opacity") {
                 op = clamp_f64(parse_f64_span(data, d.val, op), 0.0, 1.0)
             }
@@ -638,12 +656,15 @@
     let active_grad: Option<u64> = .None
     let depth: u64 = 0
     let grad_depth: u64 = 0
+    // Computed `color` of the document and of each open element, for `stop-color="currentColor"`.
+    let colors: Vec<Rgba8> = [rgba_black()]
 
     for idx in 0..events.len() {
         match events[idx] {
             .Open { name, self_close, attr_start, attr_len: attr_count } => {
                 let attrs = event_attrs[attr_start..attr_start + attr_count]
                 let ln = local_name(data, name)
+                let current = element_color(data, attrs, colors[colors.len() - 1], mut ctx.styles)
                 if find_attr(data, attrs, "id") is .Some(id) {
                     if !id.is_empty() {
                         ctx.ids.push(IdEntry { id, start: idx })
@@ -658,7 +679,7 @@
                     }
                 } else if span_eq(data, ln, "stop") {
                     if active_grad is .Some(gi) {
-                        let st = parse_grad_stop(data, attrs, mut ctx.styles)
+                        let st = parse_grad_stop(data, attrs, current, mut ctx.styles)
                         let sn = ctx.gradients[gi].stops.len()
                         if sn > 0 && st.offset < ctx.gradients[gi].stops[sn - 1].offset {
                             st.offset = ctx.gradients[gi].stops[sn - 1].offset
@@ -666,10 +687,16 @@
                         ctx.gradients[gi].stops.push(st)
                     }
                 }
-                if !self_close { depth += 1 }
+                if !self_close {
+                    depth += 1
+                    colors.push(current)
+                }
             }
             .Close { name: _ } => {
-                if depth > 0 { depth -= 1 }
+                if depth > 0 {
+                    depth -= 1
+                    colors.truncate(depth + 1)
+                }
                 if (active_grad is .Some(_)) && depth == grad_depth {
                     active_grad = .None
                 }
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,24 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg stop-color currentColor uses the color property at the stop" {
+    let cc = "<stop stop-color=\"currentColor\"/>"
+    let green: [str; 8] = [
+        "<g color=\"#00ff00\"><linearGradient id=\"g\">$cc</linearGradient></g>",
+        "<g style=\"color:#00ff00\"><defs><linearGradient id=\"g\">$cc</linearGradient></defs></g>",
+        "<linearGradient id=\"g\" color=\"#00ff00\">$cc</linearGradient>",
+        "<linearGradient id=\"g\"><stop stop-color=\"currentColor\" color=\"#00ff00\"/></linearGradient>",
+        "<linearGradient id=\"g\"><stop style=\"stop-color:CURRENTCOLOR;color:#00ff00\"/></linearGradient>",
+        "<g color=\"#00ff00\"><g color=\"#ff0000\"/><g color=\"#ff0000\"><g/></g><linearGradient id=\"g\">$cc</linearGradient></g>",
+        "<g color=\"#00ff00\"><linearGradient id=\"h\">$cc</linearGradient></g><linearGradient id=\"g\" color=\"#ff0000\" href=\"#h\"/>",
+        "<g color=\"#00ff00\"><linearGradient id=\"g\" color=\"inherit\">$cc</linearGradient></g>",
+    ]
+    for defs in green {
+        // The `color` of the painted element is not the one that counts.
+        let doc = "<svg width=\"1\" height=\"1\" color=\"#0000ff\">$defs<rect color=\"#ff0000\" width=\"1\" height=\"1\" fill=\"url(#g)\"/></svg>"
+        assert px_at(render_svg_test(doc, 0, 0, 0)?, 0, 0) == 0xFF00_FF00u32
+    }
+    let root = "<svg width=\"1\" height=\"1\" color=\"#00ff00\"><linearGradient id=\"g\">$cc</linearGradient><rect width=\"1\" height=\"1\" fill=\"url(#g)\"/></svg>"
+    assert px_at(render_svg_test(root, 0, 0, 0)?, 0, 0) == 0xFF00_FF00u32
+}
```
