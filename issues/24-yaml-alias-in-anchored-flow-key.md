**Version**
`dev` at 37a6a134, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/yamlev -o yamlev      # program below
printf '&a\n&b [*a] : v\n' | ./yamlev
printf -- '- &a old\n- &a\n  &b [*a] : v\n' | ./yamlev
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

| input | actual | expected |
|---|---|---|
| `&a⏎&b [*a] : v` | `ERR 2:5 undefined alias` | valid; `*a` is the mapping that starts on line 1 |
| `- &a old⏎- &a⏎  &b [*a] : v` | parses, but `Doc.resolve` returns the scalar `old` | `*a` is the second item's mapping |

The second form gives no error, just the wrong node. Flow mappings as keys (`&b {x: *a} : v`) and nested block mappings fail the same way.

YAML 1.2.2 section 7.1: an alias refers to the most recent preceding node with that anchor. The block mapping starts before its key, so `&a` is that node. PyYAML's `compose` resolves the first input to the mapping. Blood already gets the forms without the second anchor right, such as `&a⏎[*a] : v`.

**Cause**

In the block-value loop of `pkg/yaml/parse.blood`, an anchor on the preceding line is registered before a flow collection only if that collection has no anchor of its own. Otherwise it is attached after the key has been parsed, too late for aliases inside the key.

The patch opens the mapping early in this case, as the alias-key case already does.

**Tested**

- `blood test pkg/yaml`: 26 of 26. The new test fails without the source change.
- 30,000 random documents checked against the rule above: 916 had a wrong alias target before, 0 after.
- `yaml-test-suite` (2022-01-17): 402 of 402 before and after.

**Patch**

```diff
--- a/pkg/yaml/parse.blood
+++ b/pkg/yaml/parse.blood
@@ -475,11 +475,14 @@
                 let outer: PendingProp = take_outer_prop(mut p)
                 let pass_pp: PendingProp = inline_pp
                 let outer_anc_attached: bool = false
-                let alias_wrapper: bool = c == '*' && outer.has_anchor && alias_opens_block_map(src, p.pos)
-                if alias_wrapper {
-                    // This alias is the first key of an implicit block mapping. Open that mapping
-                    // now so its preceding-line anchor shadows older definitions while the key is
-                    // parsed; an alias node itself cannot carry the anchor.
+                let is_flow_open: bool = c == '[' || c == '{'
+                let key_wrapper: bool = outer.has_anchor && (
+                    (c == '*' && alias_opens_block_map(src, p.pos)) || (is_flow_open && inline_pp.has_anchor)
+                )
+                if key_wrapper {
+                    // This alias, or flow collection with its own anchor, can only be the first key
+                    // of an implicit block mapping. Open that mapping now so its preceding-line
+                    // anchor shadows older definitions while the key is parsed.
                     let map_idx: u32 = push_node(src, mut p, RawNode {
                         hdr: KIND_MAP,
                         aux: 0u32,
@@ -495,7 +498,7 @@
                         kind_flags: FK_BMAP_VAL,
                     }, item_start)?
                 }
-                if (c == '[' || c == '{') && outer.has_anchor && !inline_pp.has_anchor {
+                if is_flow_open && outer.has_anchor && !inline_pp.has_anchor {
                     // Register a preceding-line anchor on the flow container before parsing its
                     // body so aliases inside `[...]` / `{...}` resolve to it (and shadow any
                     // earlier anchor of the same name). If `:` follows on the same line, the
@@ -522,7 +525,7 @@
                             fail make_err(src, .InvalidTab, tab_off, "tab character cannot be used for indentation")
                         }
                         check_implicit_key_len(src, item_start, after)?
-                        if !alias_wrapper {
+                        if !key_wrapper {
                             wrap_implicit_map(src, mut p, nid, item_start.to_u32(), start_col, outer, outer_anc_attached)?
                         }
                         p.pos = after + 1u64
@@ -533,6 +536,10 @@
                         continue
                     }
                 }
+                if key_wrapper {
+                    // No `:` followed, so both anchors belong to this one node.
+                    fail make_err(src, .Syntax, item_start, "duplicate anchor on node")
+                }
                 if !prop_is_empty(outer) { attach_prop(src, mut p, nid, outer)? }
                 doc_done = finish_value(mut p)
                 need_val = false
--- a/pkg/yaml/yaml_tests.blood
+++ b/pkg/yaml/yaml_tests.blood
@@ -1158,3 +1158,28 @@
     assert num.get(root_of(num), "0x1") is .Some(_)
     assert num.get(root_of(num), "1") is .None
 }
+
+test "an alias inside an anchored flow key resolves to the enclosing block mapping" {
+    let d: Doc = parse_with("- &a old\n- &a\n  &b [*a, *b] : v\n", Options { validate_aliases: true })?
+    let .Some(m) = d.at(root_of(d), 1) else {
+        assert false
+        return
+    }
+    let .Some(key) = d.first_child(m) else {
+        assert false
+        return
+    }
+    let .Some(to_a) = d.at(key, 0) else {
+        assert false
+        return
+    }
+    let .Some(to_b) = d.at(key, 1) else {
+        assert false
+        return
+    }
+    assert d.resolve(to_a) == .Some(m)
+    assert d.resolve(to_b) == .Some(key)
+    // Without a following colon both anchors would sit on one node.
+    assert (try parse("&a\n&b [x]\n")) is .Err(_)
+    assert (try parse("&a\n&b [x,\n y] : v\n")) is .Err(_)
+}
```
