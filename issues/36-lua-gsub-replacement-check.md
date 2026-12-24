**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```lua
print(pcall(string.gsub, "abc", "x", nil))
print(pcall(string.gsub, "abc", "x", true))
print(pcall(string.gsub, "abc", "b", nil))
```

**Expected vs actual**

| line | `pkg/lua` | Lua 5.1.5 |
|---|---|---|
| 1 | `true abc 0` | `false`, bad argument #3 |
| 2 | `true abc 0` | `false`, bad argument #3 |
| 3 | `false`, bad argument #3 | `false`, bad argument #3 |

So a script that passes a missing variable as the replacement works until the first time the pattern matches. Low severity.

**Cause**

`call_string` in `pkg/lua/stdlib.blood` checks only that three arguments were passed. The type check sits inside the match loop of `pattern_gsub`, so it never runs without a match. The patch refuses `nil` and booleans up front with the same message.

**Tested**

`blood test pkg/lua`: 169 of 169, together with the patch for calls after multi-line strings that I'm reporting separately. The new test fails without the source change.

**Patch**

```diff
--- a/pkg/lua/lua_tests.blood
+++ b/pkg/lua/lua_tests.blood
@@ -609,6 +609,16 @@
     )
 }
 
+test "string.gsub validates its replacement argument even without a match" {
+    for repl in ["nil", "true", "false"] {
+        assert_err(run_lua("return string.gsub('abc', 'x', $repl)"), "bad argument #3 to 'gsub'")
+        assert_err(run_lua("return string.gsub('abc', 'b', $repl, 0)"), "bad argument #3 to 'gsub'")
+    }
+    assert_ok_str("return (string.gsub('abc', 'x', 1))", "abc")
+    assert_ok_str("return (string.gsub('abc', 'x', {}))", "abc")
+    assert_ok_str("return (string.gsub('abc', 'x', print))", "abc")
+}
+
 test "pattern gsub empty match makes progress" {
     assert_ok_str("local s, n = string.gsub('abc', '', '-'); return s .. ':' .. n", "-a-b-c-:4")
 }
--- a/pkg/lua/stdlib.blood
+++ b/pkg/lua/stdlib.blood
@@ -1051,6 +1051,9 @@
             if args.len() < 3 {
                 fail runtime_err("bad argument #3 to 'gsub' (string/function/table expected)")
             }
+            if args[2] is .Nil || args[2] is .Bool(_) {
+                fail runtime_err("bad argument #3 to 'gsub' (string/function/table expected)")
+            }
             let def_max: i64 = (vm.strings[src_id.to_u64()].len() + 1).to_i64()
             let max_n: i64 = opt_int(mut vm, args, 3, def_max, "gsub")?
             let (res_id, count) = pattern_gsub(mut vm, src_id, pat_id, args[2], max_n)?
```
