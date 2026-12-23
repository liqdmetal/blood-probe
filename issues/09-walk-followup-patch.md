Root cause, from `apps/bjq/stdlib.blood`: the host builtin's object branch buffers every output of `walk(child)` and then keeps the first (`reverse_buf` + `pop`), so the whole child generator runs eagerly and later outputs' errors surface; and top-level `walk` goes through `forward_whole`, which evaluates the builtin into a buffer before forwarding, so outputs emitted before a fault are dropped. jq's `walk` is `reduce keys_unsorted[] as $key ({}; . + {($key): ($in[$key] | walk(f))}) | f` — `reduce` takes only the first output per key — and `f` streams.

Suggested patch below (applies to dev `5fe4578751c9`; disjoint from the #2538/#2539 date patch):

- `walk_into_at` / `eval_walk_node` take `stop: Option<u64>`: object children evaluate with `.Some(1)` (first output only, via `eval_limited_buf`, so a later failing output is never demanded), array elements stay unbounded (`map`), and the final `f` application is limited when the context asks for it.
- New `walk_rebuild_at` + `walk_limited`, wired as `Builtin.Walk => walk_limited(...)` in `eval/stage.blood`: containers are rebuilt lazily and then `f` runs straight through the caller's pipe with `eval_stage_limited`, so outputs emitted before a fault reach the sink (this also covers the scalar case linked to #2146, for `walk`).
- Deep documents (depth >= `FAST_WALK_DEPTH`, 64): only the outermost `f` application is limited (`walk_root_stop`). Limiting every object frame calls the limited evaluator per nesting level and clones deep values — the existing 20,000-deep `walk` path test went 0.02 s -> 42 s when I first did that; with root-only limiting it is back to 0.02 s. Inner object frames of documents nested >= 64 deep still evaluate their child filter eagerly — the fix covers the first 64 levels plus the root.

Result vs jq 1.8.2 (before -> after):

| filter | before (dev 0.1.2) | after |
| --- | --- | --- |
| `{"a":1} \| walk(if type == "number" then (5, error("boom")) else . end)` | rc 5 `boom` | `{"a":5}` rc 0 |
| `{"a":{"b":1}} \| walk(if type == "number" then (5, error("boom")) else . end)` | rc 5 `boom` | `{"a":{"b":5}}` rc 0 |
| `{"a":[1,2]} \| walk(if type == "array" then (sort, error("boom")) else . end)` | rc 5 `boom` | `{"a":[1,2]}` rc 0 |
| `[{"a":1},{"a":2}] \| walk(if type == "number" then (., error("boom")) else . end)` | rc 5 `boom` | `[{"a":1},{"a":2}]` rc 0 |
| `[1,2] \| walk(if type == "array" then (sort, error("boom")) else . end)` | no stdout, rc 5 | stdout `[1,2]`, rc 5 |
| `1 \| walk(1, error("boom"))` | no stdout, rc 5 | stdout `1`, rc 5 |
| `"x" \| walk("a", "b", error("boom"))` | no stdout, rc 5 | stdout `"a"`, `"b"`, rc 5 |
| `[1] \| walk(if type == "number" then (5, error("boom")) else . end)` | rc 5 `boom` | rc 5 `boom` (array `map` still collects all outputs) |

Tested on Linux x86_64, dev source `5fe4578751c9` + blood 0.0.19 (tree also carries the #2538/#2539 date patch):

- `blood check apps/bjq` ok, `blood lint` on the touched files: 0 findings
- `blood test apps/bjq`: `picked=241 executed=229 passed=241 failed=0 skipped=0 refused=0 cached=12` (35 s), including a new test in `language_tests.blood` with the cases above ("walk consumes one object-child output and streams f outputs before a fault, like jq")

```diff
--- a/apps/bjq/stdlib.blood
+++ b/apps/bjq/stdlib.blood
@@ -92,6 +92,7 @@
     in_ub_arg: u64,
     env_max_d: u64,
     outer_ub: u64,
+    stop: Option<u64>,
     mut produced: buf<Value>,
 ) -> u64 needs { QueryHost } fails { Fault } {
     let in_ub = in_ub_arg;
@@ -110,7 +111,13 @@
     let m_ub = if in_ub > env_max_d { in_ub } else { env_max_d };
     let base_ub = if m_ub > FAST_WALK_DEPTH { m_ub } else { FAST_WALK_DEPTH };
     ast.max_depth_ub = base_ub;
-    try { eval_owned_into(mut ast, f, move ready, mut produced)? } catch {
+    try {
+        if stop is .Some(limit) {
+            eval_limited_buf(mut ast, f, ready, .Some(limit), mut produced)?
+        } else {
+            eval_owned_into(mut ast, f, move ready, mut produced)?
+        }
+    } catch {
         err => {
             if outer_ub > ast.max_depth_ub { ast.max_depth_ub = outer_ub }
             drain_buf_iter(mut produced);
@@ -185,10 +192,19 @@
     1
 }
 
+/// Only the root application of `f` in a deep walk is limited: limiting every object frame would
+/// run the limited evaluator once per nesting level, which clones deep values and turns a
+/// 20,000-deep walk quadratic. Inner object frames keep the eager first-output rule.
+priv fn walk_root_stop(frames: Vec<WalkPostFrame>, top: Option<u64>) -> Option<u64> {
+    if frames.len() == 0u64 { return top }
+    .None
+}
+
 priv fn walk_deep(
     mut ast: Ast,
     f: NodeId,
     move start: Value,
+    top_stop: Option<u64>,
     mut out: buf<Value>,
 ) needs { QueryHost } fails { Fault } {
     let outer_ub = ast.max_depth_ub;
@@ -212,7 +228,7 @@
             let leaf_val = handoff.pop();
             let leaf_ub = leaf_depth_ub(leaf_val);
             let produced = std.buf.new<Value>();
-            let prod_ub = eval_walk_node(mut ast, f, move leaf_val, leaf_ub, env_max_d, outer_ub, mut produced)?;
+            let prod_ub = eval_walk_node(mut ast, f, move leaf_val, leaf_ub, env_max_d, outer_ub, .None, mut produced)?;
             let stepped = false;
             while frames.len() > 0 {
                 let frame = frames.items.pop();
@@ -237,7 +253,7 @@
                         let rebuilt_ub = if dst.len() == 0 { 1u64 } else { max_c + 1u64 };
                         let rebuilt = list_of(move dst);
                         produced = std.buf.new<Value>();
-                        prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, mut produced)?
+                        prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, walk_root_stop(frames, top_stop), mut produced)?
                     },
                     .Obj(of) => {
                         let ks = move of.keys;
@@ -264,7 +280,7 @@
                         let rebuilt_ub = if a.keys.len() == 0 { 1u64 } else { max_c + 1u64 };
                         let rebuilt = a.into_value();
                         produced = std.buf.new<Value>();
-                        prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, mut produced)?
+                        prod_ub = eval_walk_node(mut ast, f, move rebuilt, rebuilt_ub, env_max_d, outer_ub, walk_root_stop(frames, top_stop), mut produced)?
                     },
                 }
             }
@@ -286,10 +302,11 @@
     f: NodeId,
     v: Value,
     depth: u64,
+    stop: Option<u64>,
     mut out: buf<Value>,
 ) needs { QueryHost } fails { Fault } {
     if depth >= FAST_WALK_DEPTH {
-        walk_deep(mut ast, f, clone_value(v), mut out)?;
+        walk_deep(mut ast, f, clone_value(v), stop, mut out)?;
         return
     }
     let rebuilt: Value = match v {
@@ -297,7 +314,7 @@
             let acc: ObjAccum = ObjAccum.new();
             for i in 0..keys.len() {
                 let child: buf<Value> = std.buf.new<Value>();
-                try { walk_into_at(mut ast, f, values.get(i), depth + 1, mut child)? } catch {
+                try { walk_into_at(mut ast, f, values.get(i), depth + 1, .Some(1u64), mut child)? } catch {
                     err => {
                         drain_buf_iter(mut child);
                         drop_value_iter(acc.into_value());
@@ -316,7 +333,7 @@
         Value.List { items } => {
             let res: buf<Value> = std.buf.new<Value>();
             for i in 0..items.len() {
-                try { walk_into_at(mut ast, f, items.get(i), depth + 1, mut res)? } catch {
+                try { walk_into_at(mut ast, f, items.get(i), depth + 1, .None, mut res)? } catch {
                     err => {
                         drain_buf_iter(mut res);
                         fail err
@@ -327,7 +344,11 @@
         },
         other => clone_value(other),
     };
-    eval_owned_into(mut ast, f, move rebuilt, mut out)?
+    if stop is .Some(limit) {
+        eval_limited_buf(mut ast, f, rebuilt, .Some(limit), mut out)?
+    } else {
+        eval_owned_into(mut ast, f, move rebuilt, mut out)?
+    }
 }
 
 priv fn walk_into(
@@ -338,9 +359,9 @@
 ) needs { QueryHost } fails { Fault } {
     let before = out.len();
     if has_depth_at_least(v, FAST_WALK_DEPTH) {
-        walk_deep(mut ast, f, clone_value(v), mut out)?
+        walk_deep(mut ast, f, clone_value(v), .None, mut out)?
     } else {
-        walk_into_at(mut ast, f, v, 0, mut out)?
+        walk_into_at(mut ast, f, v, 0, .None, mut out)?
     }
     if ast.max_depth_ub >= MAX_TREE_DEPTH {
         check_buf_depths_tracked(mut ast, mut out, before, MAX_TREE_DEPTH)?
@@ -350,10 +371,10 @@
 priv fn walk_owned_into(mut ast: Ast, arg: NodeId, move input: Value, mut out: buf<Value>) needs { QueryHost } fails { Fault } {
     let before = out.len();
     if has_depth_at_least(input, FAST_WALK_DEPTH) {
-        walk_deep(mut ast, arg, move input, mut out)?
+        walk_deep(mut ast, arg, move input, .None, mut out)?
     } else {
         let err_opt: Option<Fault> = try {
-            walk_into_at(mut ast, arg, input, 0, mut out)?;
+            walk_into_at(mut ast, arg, input, 0, .None, mut out)?;
             .None
         } catch { err => .Some(err) };
         drop_value_iter(move input);
@@ -517,3 +538,84 @@
     }
     out.push(.Str(value[start..end].clone()))
 }
+
+/// Rebuilds containers the way jq's `walk` does before applying `f`: object children are
+/// demanded one output at a time (jq's `reduce` takes only the first), array elements are
+/// collected completely (`map`), and `f` itself is NOT applied to the rebuilt value.
+priv fn walk_rebuild_at(
+    mut ast: Ast,
+    f: NodeId,
+    v: Value,
+    depth: u64,
+) -> Value needs { QueryHost } fails { Fault } {
+    if depth >= FAST_WALK_DEPTH {
+        let tmp: buf<Value> = std.buf.new<Value>();
+        walk_deep(mut ast, f, clone_value(v), .None, mut tmp)?;
+        if tmp.len() == 0u64 { fail runtime("internal: walk rebuild produced nothing") }
+        let rebuilt_v: Value = take_slot_null(mut tmp, 0u64);
+        drain_buf_iter(mut tmp);
+        return rebuilt_v
+    }
+    match v {
+        Value.Object(JsonObj { keys, values, .. }) => {
+            let acc: ObjAccum = ObjAccum.new();
+            for i in 0..keys.len() {
+                let child: buf<Value> = std.buf.new<Value>();
+                try { walk_into_at(mut ast, f, values.get(i), depth + 1, .Some(1u64), mut child)? } catch {
+                    err => {
+                        drain_buf_iter(mut child);
+                        drop_value_iter(acc.into_value());
+                        fail err
+                    },
+                };
+                if child.len() != 0 {
+                    reverse_buf(mut child);
+                    let first_c = child.pop();
+                    drain_buf_iter(mut child);
+                    acc.set(keys.get(i), move first_c)
+                }
+            }
+            guard_container_depth(mut ast, acc.into_value(), 1)?
+        },
+        Value.List { items } => {
+            let res: buf<Value> = std.buf.new<Value>();
+            for i in 0..items.len() {
+                try { walk_into_at(mut ast, f, items.get(i), depth + 1, .None, mut res)? } catch {
+                    err => {
+                        drain_buf_iter(mut res);
+                        fail err
+                    },
+                }
+            }
+            guard_container_depth(mut ast, Value.List { items: move res }, 1)?
+        },
+        other => clone_value(other),
+    }
+}
+
+/// Stage-level `walk(f)`: rebuild lazily, then run `f` on the rebuilt value straight into the
+/// caller's pipe so outputs emitted before a fault reach the sink (jq streams them too).
+priv fn walk_limited(
+    mut ast: Ast,
+    f: NodeId,
+    v: Value,
+    conts: Vec<Cont>,
+    at: u64,
+    stop: Option<u64>,
+    mut sink: EvalSink,
+) needs { std.sys.Stdio, QueryHost } fails { Fault } {
+    if has_depth_at_least(v, FAST_WALK_DEPTH) {
+        // Very deep documents keep the buffered per-level pipeline.
+        let tmp: buf<Value> = std.buf.new<Value>();
+        walk_deep(mut ast, f, clone_value(v), .None, mut tmp)?;
+        reverse_buf(mut tmp)
+        while tmp.len() > 0u64 {
+            if sink_reached(sink, stop) { return }
+            let popped: Value = tmp.pop();
+            eval_pipe_owned_limited(mut ast, conts, at, move popped, stop, mut sink)?
+        }
+        return
+    }
+    let rebuilt: Value = walk_rebuild_at(mut ast, f, v, 0u64)?;
+    eval_stage_limited(mut ast, f, conts, at, rebuilt, stop, mut sink)?
+}
--- a/apps/bjq/eval/stage.blood
+++ b/apps/bjq/eval/stage.blood
@@ -212,6 +212,7 @@
                     events_limited(mut ast, op, a, v, conts, at, stop, mut sink)?,
                 Builtin.Path => named_paths_limited(mut ast, a, v, conts, at, stop, mut sink)?,
                 Builtin.Paths => paths_limited(mut ast, .Some(a), false, v, conts, at, stop, mut sink)?,
+                Builtin.Walk => walk_limited(mut ast, a, v, conts, at, stop, mut sink)?,
                 Builtin.Select => select_limited(mut ast, a, v, conts, at, borrow_depth, stop, mut sink)?,
                 Builtin.First => first_limited(mut ast, a, v, conts, at, stop, mut sink)?,
                 Builtin.Isempty => isempty_limited(mut ast, a, v, conts, at, stop, mut sink)?,
--- a/apps/bjq/language_tests.blood
+++ b/apps/bjq/language_tests.blood
@@ -1087,6 +1087,29 @@
     CliCase { stdin: "", flags: .BundledNc, filter: "limit({}; 1)", rc: 5, out: "", err: .Any },
     CliCase { stdin: "", flags: .BundledNc, filter: "limit([]; 1)", rc: 5, out: "", err: .Any },
 ]
+/// walk(f) takes only the first output of each object child (jq's `reduce`) and streams every
+/// output of `f`; array elements are still collected completely (`map`).
+priv const WALK_LAZY: [(str, str); 5] = [
+    ("{\"a\":1} | walk(if type == \"number\" then (5, error(\"boom\")) else . end)", "{\"a\":5}"),
+    ("{\"a\":{\"b\":1}} | walk(if type == \"number\" then (5, error(\"boom\")) else . end)", "{\"a\":{\"b\":5}}"),
+    ("{\"a\":[1,2]} | walk(if type == \"array\" then (sort, error(\"boom\")) else . end)", "{\"a\":[1,2]}"),
+    ("[{\"a\":1}] | walk(if type == \"number\" then (., error(\"boom\")) else . end)", "[{\"a\":1}]"),
+    ("{\"a\":1} | walk(if type == \"number\" then (5, 6) else . end)", "{\"a\":5}"),
+]
+priv const WALK_COLLECT: [(str, str); 2] = [
+    ("[1] | walk(if type == \"number\" then (5, error(\"boom\")) else . end)", "null"),
+    ("[[1]] | walk(if type == \"array\" then (., error(\"boom\")) else . end)", "null"),
+]
+priv const WALK_CLI: [CliCase; 2] = [
+    CliCase { stdin: "", flags: .Null, filter: "1 | walk(1, error(\"boom\"))", rc: 5, out: "1\n", err: .Contains("boom") },
+    CliCase { stdin: "", flags: .Null, filter: "\"x\" | walk(\"a\", \"b\", error(\"boom\"))", rc: 5, out: "\"a\"\n\"b\"\n", err: .Contains("boom") },
+]
+test "walk consumes one object-child output and streams f outputs before a fault, like jq" {
+    check_null(WALK_LAZY)?
+    check_faults(WALK_COLLECT) { k => k is .Runtime }
+    check_cli(WALK_CLI)?
+}
+
 test "walk, limit, skip, nth, isempty, until, while and repeat match jq" {
     check_eval(GEN)?
     assert run_stream("[nth((0.5,1.5);10,20,error(\"unused\"))]", "null", .None)? == "[10,20]"
```
