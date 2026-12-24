**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

The new test in the patch below shows it. To see it fail, apply only the `grammar_tests.blood` part and run:

```sh
blood test 'grammar.EBNF class repetition gives characters back to what follows it' --engine native
```

**Expected vs actual**

`bg_compile_ebnf_ex`, then `bg_matcher_accept_bytes` and `bg_matcher_is_complete`:

| grammar | input | actual | expected |
|---|---|---|---|
| `[a-z ]+ "end"` | `the end` | refused | accepted |
| `[0-9]+ "0"` | `10` | refused | accepted |
| `[a-b]? "ac"` | `ac` | refused | accepted |
| `[a-b]{1,3} "ac"` | `aac` | refused | accepted |
| `([a-b]+){2}` | `aa` | refused | accepted |

A grammar like the first one accepts nothing at all, in all three dialects and with no compile error. xgrammar 0.2.9 accepts every one of these. In `pkg/grammar` itself, `.* "end"` already works.

**Cause**

`emit_ebnf_bitmap_node` in `pkg/grammar/ebnf/lower.blood` turns `[class]{m,n}` into one `PatSeg` and doesn't set `has_forks`. If nothing else in the grammar forks, the deterministic VM runs it. That VM stays in the class as long as the byte matches and never tries to leave. The fork VM handles this correctly; it just isn't chosen.

The patch picks the fork VM when a byte that can follow the repetition can also be in the class. Grammars without such an overlap, such as `[a-z]+ "," [a-z]+`, keep the deterministic VM, and the test checks that.

**Tested**

- `blood test pkg/grammar`: 126 of 126 with this patch alone at 13e6d06a. The new test fails without the source change.
- With this and two other `pkg/grammar` patches I'm reporting: 128 of 128 at 9dff1fc1, and 3,000 random grammars with 35,990 strings against Python's `regex` module gave no differences.
- A quick timing of `[a-z ]+ "end"` on 2,000 bytes showed no visible change. That isn't a benchmark.

**Patch**

```diff
--- a/pkg/grammar/ebnf/lower.blood
+++ b/pkg/grammar/ebnf/lower.blood
@@ -96,12 +96,14 @@
 priv fn emit_ebnf_bitmap_node(mut b: Builder, bm: [u64; 4], utf8_dot: bool, qmin: u32, qmax: u32, next_pc: u32) -> Option<u32> {
     if !utf8_dot {
         // Pure single-byte class `[...]{qmin, qmax}` -> O(1) `Inst.PatSeg`!
-        return .Some(emit_inst(mut b, Inst.PatSeg {
+        let pc: u32 = emit_inst(mut b, Inst.PatSeg {
             bitmap: bm,
             min_len: qmin,
             max_len: qmax,
             next: next_pc,
-        }))
+        });
+        if qmin < qmax { b.class_rep_pcs.push(pc); };
+        return .Some(pc)
     };
     // Multi-byte UTF-8 wildcard (`.` or `[^...]`) -> compile compact UTF-8 NFA -> `ByteDfa`?
     // Even better: for `qmin == 1 && qmax == 1`, emit a 7-state strict UTF-8 `ByteDfa`?
--- a/pkg/grammar/ebnf.blood
+++ b/pkg/grammar/ebnf.blood
@@ -8,13 +8,79 @@
 // Builder Finalizer & Preallocated Matcher Constructor
 // ============================================================================
 
+/// Whether some variable-length EBNF class repetition can be followed by a byte of its own class,
+/// as in `[a-z]+ "end"`. The deterministic VM never leaves a class while the byte still matches,
+/// so such a grammar needs the fork VM. Instructions this walk does not model, and walks past
+/// `MAX_EPS_POPS`, count as overlapping.
+priv fn class_exit_overlaps(b: Builder) -> bool {
+    if b.class_rep_pcs.len() == 0u64 { return false };
+    let ret_pcs: Vec<u32> = [];
+    for i in 0..b.insts.len() {
+        if b.insts[i] is .Call { ret, .. } { ret_pcs.push(ret); };
+    };
+    for i in 0..b.ct_nodes.len() {
+        if b.ct_nodes[i].push_ret_pc >= 0i32 { ret_pcs.push(b.ct_nodes[i].push_ret_pc.to_u32()); };
+    };
+    let stamp: Vec<u32> = Vec.filled<u32>(b.insts.len(), 0u32);
+    let work: Vec<u32> = [];
+    let budget: u32 = MAX_EPS_POPS;
+    for ci in 0..b.class_rep_pcs.len() {
+        let .PatSeg { bitmap, next: exit_pc, .. } = b.insts[b.class_rep_pcs[ci].to_u64()] else { return true };
+        let mark: u32 = ci.to_u32() + 1u32;
+        work.clear();
+        work.push(exit_pc);
+        while work.len() > 0u64 {
+            let pc: u32 = work.pop() ?? PC_EOF;
+            let pu: u64 = pc.to_u64();
+            if stamp[pu] == mark { continue };
+            stamp[pu] = mark;
+            if budget == 0u32 { return true };
+            budget -= 1u32;
+            match b.insts[pu] {
+                .Eof => { () }
+                .End => {
+                    // Any caller may be the one being returned to.
+                    if budget.to_u64() < ret_pcs.len() { return true };
+                    budget -= ret_pcs.len().to_u32();
+                    for i in 0..ret_pcs.len() { work.push(ret_pcs[i]); };
+                }
+                .Jump { target } => { work.push(target); }
+                .Fork { first, second } => { work.push(second); work.push(first); }
+                .Call { callee, .. } => { work.push(callee); }
+                .Lit { off, len, next } => {
+                    if len == 0u32 {
+                        work.push(next);
+                    } else if char_in_bitmap(bitmap, b.lits[off.to_u64()]) {
+                        return true
+                    };
+                }
+                .ChoiceTrie { root } => {
+                    let node: CTrieNode = b.ct_nodes[root.to_u64()];
+                    for i in 0..node.edge_len.to_u64() {
+                        if char_in_bitmap(bitmap, b.ct_edges[node.edge_off.to_u64() + i].byte) { return true };
+                    };
+                }
+                .PatSeg { bitmap: other, min_len, next, .. } => {
+                    if ((bitmap[0] & other[0]) | (bitmap[1] & other[1]) | (bitmap[2] & other[2]) | (bitmap[3] & other[3])) != 0u64 {
+                        return true
+                    };
+                    if min_len == 0u32 { work.push(next); };
+                }
+                _ => { return true }
+            };
+        };
+    };
+    false
+}
+
 priv fn finalize_builder(move b: Builder, entry_pc: u32) -> Option<CompiledGrammar> {
     if b.err_code != 0i32 { return .None };
+    let has_forks: bool = b.has_forks || class_exit_overlaps(b);
     .Some(CompiledGrammar {
         vocab_h: b.vocab_h,
         dialect: b.dialect,
         any_whitespace: b.any_whitespace,
-        has_forks: b.has_forks,
+        has_forks,
         entry_pc,
         insts: b.insts,
         lits: b.lits,
--- a/pkg/grammar/grammar_tests.blood
+++ b/pkg/grammar/grammar_tests.blood
@@ -948,6 +948,48 @@
     assert impl_shadow_compare_step(rows2[10..20], own_b, 269u32, mut fd) == 0i32;
 }
 
+priv fn ebnf_verdicts(vh: u64, src: str, accept: [str], reject: [str]) -> bool {
+    let err: [i32; 1] = [0i32];
+    let gh: u64 = impl_compile_ebnf_ex(vh, src, b"root", mut err);
+    if gh == 0u64 { return false };
+    defer impl_grammar_free(gh);
+    let mh: u64 = impl_matcher_new(gh);
+    if mh == 0u64 { return false };
+    defer impl_matcher_free(mh);
+    for s in accept {
+        if impl_matcher_reset(mh) != 0i32 { return false };
+        if s.len() > 0u64 && impl_matcher_accept_bytes(mh, s) != 1i32 { return false };
+        if impl_matcher_is_complete(mh) != 1i32 { return false };
+    };
+    for s in reject {
+        if impl_matcher_reset(mh) != 0i32 { return false };
+        let rc: i32 = if s.len() == 0u64 { 1i32 } else { impl_matcher_accept_bytes(mh, s) };
+        if rc < 0i32 || rc == 1i32 && impl_matcher_is_complete(mh) == 1i32 { return false };
+    };
+    true
+}
+
+test "EBNF class repetition gives characters back to what follows it" {
+    let vh: u64 = make_rich_test_vocab(DIALECT_XGRAMMAR);
+    defer impl_vocab_free(vh);
+    assert ebnf_verdicts(vh, "root ::= [a-z]+ \"end\"", ["bend", "endend", "xend"], ["end", "en", "enda"]);
+    assert ebnf_verdicts(vh, "root ::= [0-9]* \"0\"", ["0", "10", "100"], ["", "1", "01"]);
+    assert ebnf_verdicts(vh, "root ::= [ab]? \"ac\"", ["ac", "aac", "bac"], ["bc", "abac"]);
+    assert ebnf_verdicts(vh, "root ::= [ab]{1,3} [b]", ["ab", "bb", "aabb"], ["b", "a", "aaabb"]);
+    // The overlap is only visible through a rule return, a choice, or a nullable class.
+    assert ebnf_verdicts(vh, "root ::= w \"b\"\nw ::= [ab]+", ["ab", "bbb"], ["b", "a"]);
+    assert ebnf_verdicts(vh, "root ::= [ab]+ (\"c\" | \"bd\")", ["ac", "abd", "abc"], ["bd", "c"]);
+    assert ebnf_verdicts(vh, "root ::= [ab]+ [x]? \"b\"", ["ab", "axb"], ["b", "xb"]);
+
+    // Classes that cannot match what follows keep the deterministic VM.
+    let err: [i32; 1] = [0i32];
+    for src in ["root ::= [a-z]+ \",\" [a-z]+", "root ::= w \"=\" w \";\"\nw ::= [a-z]+", "root ::= [0-9]+"] {
+        let gh: u64 = impl_compile_ebnf_ex(vh, src, b"root", mut err);
+        assert gh != 0u64 && impl_grammar_has_forks(gh) == 0u32;
+        impl_grammar_free(gh);
+    };
+}
+
 test "compile forms report BG_ERR_HANDLE on out_err before reading the source bytes" {
     let z: [i32; 1] = [0i32];
 
--- a/pkg/grammar/schema/emit.blood
+++ b/pkg/grammar/schema/emit.blood
@@ -40,6 +40,7 @@
         ord_has_later_req: [],
         any_val_pc: -1i32,
         any_val_no_ws_pc: -1i32,
+        class_rep_pcs: [],
         ref_paths: [],
         ref_pcs: [],
     }
--- a/pkg/grammar/types.blood
+++ b/pkg/grammar/types.blood
@@ -649,6 +649,8 @@
     priv ord_has_later_req: Vec<u8>,
     priv any_val_pc: i32,
     priv any_val_no_ws_pc: i32,
+    // Variable-length EBNF class repetitions whose exits `finalize_builder` checks for overlap.
+    priv class_rep_pcs: Vec<u32>,
     priv ref_paths: Vec<str>,
     priv ref_pcs: Vec<u32>,
 }
```
