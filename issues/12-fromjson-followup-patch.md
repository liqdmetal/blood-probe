One more from jq 1.8.2's own `tests/jq.test` (the last non-depth block that differed): `fromjson` on a single-quoted literal, e.g. `"'a'"`-style JSON. jq's `check_literal` (`jv_parse.c`) reports any scanned bare token whose first byte is `'` as `Invalid string literal; expected ", but got '`; bjq's loose reader fell through to `Invalid numeric literal`.

Patch: in `stream/reader.blood` `json_atom`, choose that message when the token's first byte is `0x27` (it keeps the existing ` at EOF` suffix logic and the caller's ` at line L, column C (while parsing '...')` wrapper). Checked against jq 1.8.2 on `{'a': 123}`, `['x']`, `'x'` (EOF form) and `{"a": 'b'}` — byte-identical catch output. A new test in `cli_tests.blood` asserts all four, and the jq.test comparison moves from 12 differing blocks to 11 (the 11 remaining are only the deliberate depth-guard blocks).

Tested on the same tree as the previous comments (dev `5fe4578751c9` + blood 0.0.19, patches 08/09/10 + the todate/format-key/flags patch applied): `blood check apps/bjq` ok, `blood lint` on the two touched files 0 findings, `blood test apps/bjq` `picked=244 executed=232 passed=244 failed=0` (35 s).

```diff
--- a/apps/bjq/stream/reader.blood
+++ b/apps/bjq/stream/reader.blood
@@ -85,7 +85,14 @@
         Fault { .. } => {
             let literal = text.len > 0 && (text.byte(0) == 't' || text.byte(0) == 'f'
                 || (text.len > 1 && text.byte(0) == 'n' && text.byte(1) == 'u'))
-            let msg = if literal { "Invalid literal" } else { "Invalid numeric literal" }
+            // jq's check_literal gives this error whenever the scanned bare token opens with `'`.
+            let msg = if text.len > 0 && text.byte(0) == 39u8 {
+                "Invalid string literal; expected \", but got '"
+            } else if literal {
+                "Invalid literal"
+            } else {
+                "Invalid numeric literal"
+            }
             fail parse_fault(if eof { msg.concat(" at EOF") } else { msg.clone() })
         },
     }
--- a/apps/bjq/cli_tests.blood
+++ b/apps/bjq/cli_tests.blood
@@ -907,3 +907,21 @@
         }
     }
 }
+
+// fromjson: jq's check_literal reports a bare token opening with a single quote as a string-literal error.
+test "fromjson reports jq 1.8.2 single-quote literal message" {
+    provide { std.sys.MemFs } {
+        let (rc0, out0, err0) = cli_text("\"{'a': 123}\"", ["-c", "try fromjson catch ."])?
+        assert out0 == "\"Invalid string literal; expected \\\", but got ' at line 1, column 5 (while parsing '{'a': 123}')\"
+" && err0 == ""
+        let (rc1, out1, err1) = cli_text("\"['x']\"", ["-c", "try fromjson catch ."])?
+        assert out1 == "\"Invalid string literal; expected \\\", but got ' at line 1, column 5 (while parsing '['x']')\"
+" && err1 == ""
+        let (rc2, out2, err2) = cli_text("\"'x'\"", ["-c", "try fromjson catch ."])?
+        assert out2 == "\"Invalid string literal; expected \\\", but got ' at EOF at line 1, column 3 (while parsing ''x'')\"
+" && err2 == ""
+        let (rc3, out3, err3) = cli_text("\"{\\\"a\\\": 'b'}\"", ["-c", "try fromjson catch ."])?
+        assert out3 == "\"Invalid string literal; expected \\\", but got ' at line 1, column 10 (while parsing '{\\\"a\\\": 'b'}')\"
+" && err3 == ""
+    }
+}
```
