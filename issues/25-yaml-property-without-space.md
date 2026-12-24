**Version**
`dev` at 37a6a134, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/yamlev -o yamlev      # program below
for y in '!t[a]' '&a[a]' '[&a{b: c}]' '!<x>[a]' '!<x>"a"'; do printf '%s\n' "$y" | ./yamlev; done
```
<details><summary>Test program: <code>apps/yamlev</code>, prints the parse events</summary>

`package.blood`
```blood
Package {
    name: "yamlev"
    src: "."
    entry: "yamlev.main"
    ffi: Ffi {}
    deps: [Dep { name: "yaml" }]
}
```
`main.blood`
```blood
namespace yamlev

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        let opts = yaml.Options.default()
        opts.validate_aliases = true
        match (try yaml.parse_bytes_with(s, opts)) {
            .Ok(d) => o.push_str(d.to_events())
            .Err(e) => o.push_str("ERR ${e.line}:${e.col} ${e.msg}\n")
        }
    }?
    0
}
```
</details>

**Expected vs actual**

- Actual: the first four parse. `!t[a]` becomes a sequence tagged `!t`. The last one, a quoted scalar, is refused with `expected whitespace after verbatim tag`.
- Expected: a syntax error for all five. YAML 1.2.2 rule [161] `ns-flow-node` requires `s-separate` between the properties and the content, and `[ ] { } ,` can't be part of an anchor name or a tag shorthand.

Parsers don't all agree: libyaml refuses the first four, PyYAML refuses the two anchor forms, and ruamel.yaml accepts the first three. This report rests on the grammar and on the package refusing `!<x>"a"` already. Low severity: valid documents are not affected.

**Cause**

`parse_inline_props` and `parse_flow_props` in `pkg/yaml/parse_cold.blood` skip white space after a property but never require it.

**Tested**

- `blood test pkg/yaml`: 26 of 26. The new test fails without the source change.
- `!t [a]`, `[!t, &a]`, `{!t, &a : !t}`, `!t` and `&a` are still accepted.
- `yaml-test-suite` (2022-01-17): 402 of 402 before and after.

**Patch**

```diff
--- a/pkg/yaml/parse_cold.blood
+++ b/pkg/yaml/parse_cold.blood
@@ -348,6 +348,16 @@
     (a_start.to_u32(), a_len.to_u32() | TAG_IN_ARENA)
 }
 
+/// Fails unless the node property ending at `pos` is separated from what follows (YAML 1.2.2
+/// [161] `ns-flow-node`): whitespace, a line break, EOF or, in flow context, `,`, `]` or `}`.
+@cold
+priv fn check_prop_end(src: [u8], pos: u64, in_flow: bool) fails { Error } {
+    if pos >= src.len { return }
+    let c: u8 = src[pos]
+    if is_ws(c) || is_break(c) || (in_flow && (c == ',' || c == ']' || c == '}')) { return }
+    fail make_err(src, .Syntax, pos, "expected whitespace after anchor or tag")
+}
+
 /// Parses zero or more `&anchor` / `!tag` properties on the same line starting at `p.pos`.
 @cold
 priv fn parse_inline_props(src: [u8], mut p: Parser) -> PendingProp fails { Error } {
@@ -383,6 +393,7 @@
         } else {
             break
         }
+        check_prop_end(src, p.pos, false)?
         let after: u64 = skip_hws(src, p.pos)
         if after < n && (src[after] == '&' || src[after] == '!') {
             p.pos = after
@@ -416,6 +427,7 @@
             pp.anchor_start = a_start.to_u32()
             pp.anchor_len = (a_end - a_start).to_u32()
             p.pos = a_end
+            check_prop_end(src, p.pos, true)?
             skip_flow_ws(src, mut p, block_indent)?
         } else if c == '!' {
             if pp.has_tag {
@@ -425,6 +437,7 @@
             pp.has_tag = true
             pp.tag_start = ts
             pp.tag_len = tl
+            check_prop_end(src, p.pos, true)?
             skip_flow_ws(src, mut p, block_indent)?
         } else {
             break
--- a/pkg/yaml/yaml_tests.blood
+++ b/pkg/yaml/yaml_tests.blood
@@ -1158,3 +1158,12 @@
     assert num.get(root_of(num), "0x1") is .Some(_)
     assert num.get(root_of(num), "1") is .None
 }
+
+test "an anchor or tag needs white space before a flow collection" {
+    for bad in ["!t[a]", "&a[a]", "[!t[a]]", "[&a{b: c}]", "{!t{} : a}", "!<x>[a]"] {
+        assert (try parse(bad)) is .Err(_)
+    }
+    for good in ["!t [a]", "[!t, &a]", "{!t, &a : !t}", "!t", "&a\n[a]", "[&a\n[a]]"] {
+        assert (try parse(good)) is .Ok(_)
+    }
+}
```
