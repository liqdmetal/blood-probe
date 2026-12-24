**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/svgpx -o svgpx      # program below
S='<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">'
echo "$S"'<rect width="30" height="30" style="/* c */fill:red"/></svg>' | ./svgpx
echo "$S"'<rect width="30" height="30" style="fill:red !important;fill:blue"/></svg>' | ./svgpx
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

Pixel (15,15):

| style | `pkg/svg` | resvg, CairoSVG |
|---|---|---|
| `/* c */fill:red` | `0,0,0,255` (the default black) | `255,0,0,255` |
| `fill:red !important;fill:blue` | `0,0,255,255` | `255,0,0,255` |

Both are ordinary CSS. Skia supports neither. The README lists inline `style="..."` as supported and only `<style>` stylesheets as missing.

**Cause**

`parse_style_into` in `pkg/svg/parse.blood` splits only on `;` and `:`. So `/* c */fill` becomes the property name, and `red !important` the value. The patch skips comments, and lets `!important` win over later normal declarations.

**Tested**

- `blood test pkg/svg`: 79 of 79. The new test, with 10 style strings, fails without the source change.
- 500 random style strings against resvg: 283 differed before, 67 after. In 30 of those 67, resvg agreed with the old output. CairoSVG never did, and the ones I read look like resvg dropping a declaration after certain comments.

**Patch**

```diff
--- a/pkg/svg/parse.blood
+++ b/pkg/svg/parse.blood
@@ -230,22 +230,72 @@
     validate_svg_xml_with(data, MAX_SVG_XML_EVENTS, MAX_SVG_XML_ATTRS)?
 }
 
-/// Parses semicolon-separated inline CSS declarations (`k: v; ...`) into `out`.
+/// Drops whitespace and CSS comments from both ends of `s`.
+priv fn trim_css(data: [u8], s: Span) -> Span {
+    let first = s.end
+    let last = s.end
+    let i = s.start
+    while i < s.end {
+        if data[i] == '/' && i + 1 < s.end && data[i + 1] == '*' {
+            i = std.num.min(s.end, std.bytes.find(data, i + 2, s.end, "*/") + 2)
+            continue
+        }
+        if !is_xml_ws(data[i]) {
+            if first == s.end { first = i }
+            last = i + 1
+        }
+        i += 1
+    }
+    Span { start: first, end: last }
+}
+
+/// Position of the next `c` outside a CSS comment, or `end`.
+priv fn find_css_byte(data: [u8], start: u64, end: u64, c: u8) -> u64 {
+    let i = start
+    while i < end && data[i] != c {
+        if data[i] == '/' && i + 1 < end && data[i + 1] == '*' {
+            i = std.num.min(end, std.bytes.find(data, i + 2, end, "*/") + 2)
+        } else { i += 1 }
+    }
+    i
+}
+
+/// Splits a trailing `!important` off the declaration value `v`.
+priv fn split_important(data: [u8], v: Span) -> (Span, bool) {
+    if v.len() < 10 || !span_eq_ascii_lower(data, Span { start: v.end - 9, end: v.end }, "important") { return (v, false) }
+    let rest = trim_css(data, Span { start: v.start, end: v.end - 9 })
+    if rest.is_empty() || data[rest.end - 1] != '!' { return (v, false) }
+    (trim_css(data, Span { start: rest.start, end: rest.end - 1 }), true)
+}
+
+/// Parses semicolon-separated inline CSS declarations (`k: v; ...`) into `out`. Declarations marked
+/// `!important` come last, so applying `out` in order gives them precedence.
 priv fn parse_style_into(data: [u8], s: Span, mut out: Vec<XmlAttr>) {
     out.clear()
+    let has_important = push_style_decls(data, s, false, mut out)
+    if has_important { let _ = push_style_decls(data, s, true, mut out) }
+}
+
+/// Appends the declarations of `s` whose `!important` flag equals `important`; returns whether any
+/// declaration has the flag.
+priv fn push_style_decls(data: [u8], s: Span, important: bool, mut out: Vec<XmlAttr>) -> bool {
+    let has_important = false
     let i = s.start
     while i < s.end {
-        let semi = std.bytes.find_byte(data, i, s.end, ';')
-        let colon = std.bytes.find_byte(data, i, semi, ':')
-        if colon < semi {
-            let k = trim_span(data, Span { start: i, end: colon })
-            let v = trim_span(data, Span { start: colon + 1, end: semi })
-            if !k.is_empty() && !v.is_empty() {
+        let semi = find_css_byte(data, i, s.end, ';')
+        let decl = trim_css(data, Span { start: i, end: semi })
+        let colon = find_css_byte(data, decl.start, decl.end, ':')
+        if colon < decl.end {
+            let k = trim_css(data, Span { start: decl.start, end: colon })
+            let (v, flag) = split_important(data, trim_css(data, Span { start: colon + 1, end: decl.end }))
+            if flag { has_important = true }
+            if flag == important && !k.is_empty() && !v.is_empty() {
                 out.push(XmlAttr { name: k, val: v })
             }
         }
         i = semi + 1
     }
+    has_important
 }
 
 /// Fast ASCII float parser for SVG coordinates, lengths, and numbers.
--- a/pkg/svg/svg_tests.blood
+++ b/pkg/svg/svg_tests.blood
@@ -1390,3 +1390,23 @@
     // Right 4x4: display="none" suppresses the entire <use> subtree unconditionally.
     assert px_at(pic, 6, 2) == 0u32
 }
+
+test "svg inline style accepts CSS comments and !important" {
+    let red: [str; 10] = [
+        "/* c */fill:#ff0000",
+        "fill:#ff0000/* c */",
+        "stroke:none;/* a: b; */fill/**/:/**/#ff0000 /* /* */;",
+        "fill/* a:b; */:#ff0000",
+        "fill:#ff0000 !important",
+        "fill:#ff0000! /**/ IMPORTANT",
+        "fill:#ff0000!important;fill:#0000ff",
+        "fill:#00ff00!important;fill:#ff0000!important;fill:#0000ff",
+        "fill:#0000ff;fill:#ff0000",
+        "fill:#ff0000;fill:#0000ff important;fill:!important;fill:#0000ff /* open",
+    ]
+    for style in red {
+        let doc = "<svg width=\"1\" height=\"1\"><rect width=\"1\" height=\"1\" style=\"${style}\"/></svg>"
+        let px = px_at(render_svg_test(doc, 0, 0, 0)?, 0, 0)
+        assert px == (if style.ends_with("open") { 0xFFFF_0000u32 } else { 0xFF00_00FFu32 })
+    }
+}
```
