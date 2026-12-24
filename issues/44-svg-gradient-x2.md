**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<linearGradient id="g" gradientUnits="userSpaceOnUse"><stop stop-color="red"/><stop offset="1" stop-color="blue"/></linearGradient><rect width="100" height="100" fill="url(#g)"/></svg>' | ./svgpx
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
- Expected: a ramp from red to blue across the whole width. Pixel (50,50) is `126,0,129,255` in resvg, CairoSVG and Skia.
- Actual: everything after the first column is blue. Pixel (50,50) is `0,0,255,255`.

SVG 1.1 section 13.2.2 on `x2`: "If the attribute is not specified, the effect is as if a value of '100%' were specified."

**Cause**

`linear_gradient_new` sets `x2 = 1.0`, which is right only for `objectBoundingBox`. `parse_grad_elem` and the `href` handling in `pkg/svg/svg.blood` never turn it into the viewport width. The patch does so in both places.

**Tested**

- `blood test pkg/svg`: 79 of 79. The new test fails without the source change.
- 500 random documents with such gradients against resvg: 371 were clearly off before, 0 after.

**Patch**

```diff
--- a/pkg/svg/svg.blood
+++ b/pkg/svg/svg.blood
@@ -566,6 +566,8 @@
         else if span_eq(data, ts, "reflect") { g.spread = .Reflect; g.has_spread = true }
         else if span_eq(data, ts, "repeat") { g.spread = .Repeat; g.has_spread = true }
     }
+    // `x2` defaults to 100%, which in user space is the viewport width.
+    if g.units is .UserSpaceOnUse { g.x2 = vp.ref_w }
     if find_attr(data, attrs, "x1") is .Some(s) {
         let st_s = trim_span(data, s)
         let v = parse_grad_coord(data, s, g.units, vp.ref_w, std.f64.NAN)
@@ -806,6 +808,7 @@
                 if !grads[c].has_units && grads[ti].has_units {
                     grads[c].units = grads[ti].units
                     grads[c].has_units = true
+                    if grads[c].units is .UserSpaceOnUse && !grads[c].has_x2 { grads[c].x2 = grads[c].ref_w }
                     if grads[c].units is .UserSpaceOnUse && grads[c].pct_mask != 0u8 {
                         let pm = grads[c].pct_mask
                         if (pm & 1u8) != 0u8 { grads[c].x1 *= grads[c].ref_w }
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,13 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg userSpaceOnUse gradient without x2 spans the viewport width" {
+    let doc = "<svg width=\"100\" height=\"2\"><linearGradient id=\"g\" gradientUnits=\"userSpaceOnUse\"><stop stop-color=\"#000000\"/><stop offset=\"1\" stop-color=\"#ffffff\"/></linearGradient><linearGradient id=\"h\" href=\"#g\"/><rect width=\"100\" height=\"1\" fill=\"url(#g)\"/><rect y=\"1\" width=\"100\" height=\"1\" fill=\"url(#h)\"/></svg>"
+    let pic = render_svg_test(doc, 0, 0, 0)?
+    // Row 0 has the units on the gradient itself, row 1 inherits them through `href`.
+    for y in 0u64..2u64 {
+        let mid = px_at(pic, 50, y) & 0xFFu32
+        assert mid >= 124u32 && mid <= 134u32
+    }
+}
```
