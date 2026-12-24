**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

The new test in the patch below shows it. To see it fail, apply only the `grammar_tests.blood` part and run:

```sh
blood test 'grammar.raw regex dot and negated class match whole UTF-8 scalars in every dialect' --engine native
```

**Expected vs actual**

`bg_compile_regex` with a vocabulary in the LLGuidance or RFC 8259 dialect:

| pattern | input | actual | expected |
|---|---|---|---|
| `a.` | `aé`, `a😀` | refused | accepted |
| `b[^a]` | `bé` | refused | accepted |
| `.c` | `éc` | refused | accepted |
| `a.` | bytes `61 C3` (not valid UTF-8) | accepted | refused |

The XGRAMMAR dialect gets all of these right, and so does `pattern` in a JSON schema in every dialect. So this looks like an oversight, not a dialect choice. The README also says that classes in `bg_compile_regex`, including negated ranges, become UTF-8 byte transitions.

With constrained decoding, a model can't produce a non-ASCII character where the pattern allows one, and it can produce broken UTF-8.

**Cause**

In `pkg/grammar/dfa/regex_parse.blood`, the branches for `.` and for negated classes outside XGRAMMAR build a 256-entry *byte* set. Any single byte from `0x80` up then counts as a whole character. The patch keeps the ASCII part and adds the multi-byte part with `nfa_wire_char_set`, as the XGRAMMAR branch does.

**Tested**

- `blood test pkg/grammar`: 126 of 126 with this patch alone at 13e6d06a, and 128 of 128 at 9dff1fc1 with the two other `pkg/grammar` patches I'm reporting. The new test fails without the source change.
- 1,192 random patterns with 18,465 strings in each of the two dialects, against an independent character-level matcher: no differences.

**Patch**

```diff
--- a/pkg/grammar/dfa/regex_parse.blood
+++ b/pkg/grammar/dfa/regex_parse.blood
@@ -477,14 +477,13 @@
                 base
             }
         } else {
-            let lim_u: u32 = if has_multibyte_all { 128u32 } else { 256u32 };
-            for cu in 0u32..lim_u {
+            for cu in 0u32..0x80u32 {
                 let cb: u8 = cu.to_u8();
                 if !char_in_bitmap(bm, cb) {
                     bm_set_raw(mut inv, cb);
                 };
             };
-            nfa_single_bitmap(mut nfa, inv)
+            nfa_wire_char_set(mut nfa, inv, include_all_mb, false, rx.dialect)
         };
         if !has_multibyte_all && has_mb_excl {
             let comp_lo: Vec<u32> = [];
@@ -585,13 +584,13 @@
             };
             nfa_wire_char_set(mut nfa, dot_bm, true, false, rx.dialect)
         } else {
-            for cu in 0u32..256u32 {
+            for cu in 0u32..0x80u32 {
                 let cb: u8 = cu.to_u8();
                 if cb != '\n' && cb != '\r' {
                     bm_set_raw(mut dot_bm, cb);
                 };
             };
-            nfa_single_bitmap(mut nfa, dot_bm)
+            nfa_wire_char_set(mut nfa, dot_bm, true, false, rx.dialect)
         }
     } else if c == '^' {
         rx.pos += 1u64;
--- a/pkg/grammar/grammar_tests.blood
+++ b/pkg/grammar/grammar_tests.blood
@@ -9930,3 +9930,28 @@
     assert !r3_schema_accepts(vh, s2, -1i32, "{\"a\":1}");
     assert r3_schema_accepts(vh, s2, -1i32, "{\"b\":2}");
 }
+
+test "raw regex dot and negated class match whole UTF-8 scalars in every dialect" {
+    let err: [i32; 1] = [0i32];
+    for d in [DIALECT_XGRAMMAR, DIALECT_LLGUIDANCE, DIALECT_RFC8259] {
+        let vh: u64 = make_rich_test_vocab(d);
+        defer impl_vocab_free(vh);
+        for p in ["^a.b$", "^a[^x]b$", "^a[^x-z]b$", "^a[^é]b$"] {
+            let gh: u64 = impl_compile_regex(vh, p, 0u32, mut err);
+            assert gh != 0u64;
+            defer impl_grammar_free(gh);
+            let mh: u64 = impl_matcher_new(gh);
+            defer impl_matcher_free(mh);
+            for s in ["acb", "aüb", "a漢b", "a😀b"] {
+                assert impl_matcher_reset(mh) == 0i32;
+                assert impl_matcher_accept_bytes(mh, s) == 1i32;
+                assert impl_matcher_is_complete(mh) == 1i32;
+            };
+            // A lone lead or continuation byte is not a character.
+            for bad in [0x80u8, 0xc3u8, 0xffu8] {
+                assert impl_matcher_reset(mh) == 0i32;
+                assert impl_matcher_accept_bytes(mh, [0x61u8, bad, 0x62u8]) == 0i32;
+            };
+        };
+    };
+}
```
