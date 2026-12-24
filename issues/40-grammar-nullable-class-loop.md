**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**

The new test in the patch below shows it. To see it fail, apply only the `grammar_tests.blood` part and run:

```sh
blood test 'grammar.EBNF repetition of a nullable class matches instead of reporting BG_ERR_LIMIT' --engine native
```

**Expected vs actual**

`root ::= ([a-c]?)*` compiles without an error. Then:

- Actual: `bg_matcher_accept_bytes` with `aa` and `bg_matcher_fill_bitmask` both return `-5` (`BG_ERR_LIMIT`) at the first byte.
- Expected: the input is accepted, and the mask holds `a`, `b`, `c` and the stop token.

The same happens with `([a-c]*)*`, `([a-c]?)+`, `([a-c]?){2,}`, `r*` with `r ::= [a-c]*`, and the more natural `([a-z]* ","?)* "."`. All three dialects are affected. xgrammar 0.2.9 accepts all of these, and so does `pkg/grammar` for the literal form `("a"?)*` and the regex form `([a-c]?)*`.

The calls fail fast with an error code. They don't hang.

**Cause**

In `step_byte_multi` (`pkg/grammar/vm/step_multi.blood`), a class that can match nothing pushes the state after it. That is the loop's fork, which pushes the same class again. Nothing remembers visited states, so the walk goes round until `MAX_EPS_POPS`. `walk_eps_fork` in `vm/arena.blood` already drops repeated states.

With the patch, `step_byte_multi` does so too after 32 work items, so short walks don't pay for it.

**Tested**

- `blood test pkg/grammar`: 126 of 126 with this patch alone at 13e6d06a, and 128 of 128 at 9dff1fc1 with the two other `pkg/grammar` patches I'm reporting. The new test fails without the source change.
- 300 random grammars: `BG_ERR_LIMIT` 643 times before, never after. Another random set still reached the limit in 115 of 39,618 strings. The few of those I looked at are rules that call themselves without consuming input.

**Patch**

```diff
--- a/pkg/grammar/grammar_tests.blood
+++ b/pkg/grammar/grammar_tests.blood
@@ -9918,6 +9918,27 @@
     assert !r3_schema_accepts(vh_x, s_neg_empty_0, -1i32, "1");
 }
 
+test "EBNF repetition of a nullable class matches instead of reporting BG_ERR_LIMIT" {
+    let vh: u64 = make_rich_test_vocab(DIALECT_XGRAMMAR);
+    defer impl_vocab_free(vh);
+    let err: [i32; 1] = [0i32];
+    for src in ["root ::= ([a-c]?)*", "root ::= ([a-c]*)+", "root ::= ([a-c]?){2,}", "root ::= r*\nr ::= [a-c]*", "root ::= ([ab]* [c]?)*"] {
+        let gh: u64 = impl_compile_ebnf_ex(vh, src, b"root", mut err);
+        assert gh != 0u64;
+        defer impl_grammar_free(gh);
+        let mh: u64 = impl_matcher_new(gh);
+        assert mh != 0u64;
+        defer impl_matcher_free(mh);
+        assert impl_matcher_accept_bytes(mh, b"abcba") == 1i32;
+        assert impl_matcher_is_complete(mh) == 1i32;
+        assert impl_matcher_accept_bytes(mh, b"d") == 0i32;
+        let mask: Vec<u32> = Vec.filled<u32>(impl_vocab_mask_words(vh).to_u64(), 0u32);
+        assert impl_matcher_fill_bitmask(mh, mut mask) == 0i32;
+        assert mask_bit(mask, byte_tok_id('a').to_u32());
+        assert !mask_bit(mask, byte_tok_id('d').to_u32());
+    };
+}
+
 test "w33anyof: anyOf object-sibling merge dereferences ref branch constraints" {
     let vh: u64 = make_rich_test_vocab(DIALECT_RFC8259);
     defer impl_vocab_free(vh);
--- a/pkg/grammar/types.blood
+++ b/pkg/grammar/types.blood
@@ -64,6 +64,8 @@
 priv const HIST_CAP: u64 = 256u64;
 priv const MAX_MULTI_STATES: u64 = 4096u64;
 priv const MAX_EPS_POPS: u32 = 16384u32;
+/// Work items one fork byte step expands before it starts dropping repeated states.
+priv const STEP_DEDUP_POPS: u32 = 32u32;
 priv const MAX_DFS_STACK: u64 = 262144u64;
 
 // Compile-time DoS protection budgets
--- a/pkg/grammar/vm/step_multi.blood
+++ b/pkg/grammar/vm/step_multi.blood
@@ -39,6 +39,10 @@
     work.clear();
     work.push(st_in);
     let pops: u32 = 0u32;
+    // A repeated nullable body (`([a-z]?)*`) makes the skip edges below cyclic. Short walks stay
+    // free of bookkeeping, and longer ones drop states they already expanded.
+    let seen: Vec<MachineState> = [];
+    let spill: SeenSpill = SeenSpill { buckets: [] };
 
     while work.len() > 0u64 {
         if ar.limit_hit { break };
@@ -50,6 +54,9 @@
         let top: u64 = work.len() - 1u64;
         let st: MachineState = work[top];
         let _ = work.pop() ?? st;
+        if pops > STEP_DEDUP_POPS && seen_contains_or_add_spill(ar.frames.view_of(), mut seen, mut spill, st) {
+            continue
+        };
 
         let inst: Inst = g.insts[st.pc.to_u64()];
         match inst {
```
