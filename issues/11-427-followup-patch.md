The remaining three rows from your reproduction table now match jq 1.8.2 as well — `todate`, format strings in object-key position, and `-c`/`--tab`/`--indent` order. Patch below; it applies on top of the patch in my previous comment (plus the #2538/#2539 and #2517 patches).

Changes:

- **`todate` / `todateiso8601`** (`stdlib/collections_dates.blood`): jq defines `todate` as `strftime("%Y-%m-%dT%H:%M:%SZ")` (`builtin.jq:75`), so `todate_into` now calls the same `time_apply(Builtin.Strftime, …)` path the `strftime` builtin uses instead of hand-formatting seconds. That makes it accept a number *or* a broken-down array (`1700000000 | gmtime | todate`, `[] | todate`, `[2024,2,15] | todate` → `"2024-03-15T00:00:00Z"`), normalize out-of-range arrays via the existing `civil_of_array` path, and report jq's errors on non-datetime input (`"x" | todate`, `null | todate` → `strftime/1 requires parsed datetime inputs`). Years outside 0000–9999 now print the way glibc's `%Y` does, as jq does: `253402300800 | todate` → `"10000-01-01T00:00:00Z"`, `-62135596800 | todate` → `"1-01-01T00:00:00Z"` (no zero-pad below 1000), `1e12` → `"33658-09-27T01:46:40Z"`, `-62135596801` → `"0-12-31T23:59:59Z"`; `1e18` → `error converting number of seconds since epoch to datetime` (same as jq). `stdlib_tests.blood` expectations that encoded the old limits (`"0001-…"`, `refuses(…, 253402300800)`) are updated to jq 1.8.2's answers.
- **Format strings as object keys** (`query/primary.blood` `parse_object`): added the `@` case next to the string/`(expr)`/`$var` cases. `{@base64 "k":3}` → `{"k":3}`, `{@uri "a b":3}` → `{"a b":3}`, `{@base64 "a\(1)b":3}` → `{"aMQ==b":3}`; a literal-only format key never runs the formatter (jq does the same, so `{@nope "x":1}` → `{"x":1}`); shorthand works too: `{@base64 "k"}` on `{"k":5}` → `{"k":5}`, `{@base64 "a\(1)b"}` → `{"aMQ==b":null}`.
- **`-c` / `--tab` / `--indent` order** (`main.blood`): `compact` is now decided in the same command-line `hits` loop as the layout flags instead of from the decoded boolean: `-c` sets compact, `--tab` and a valid `--indent N` clear it. Matches jq's "last flag wins": `-c --tab` → tab-indented, `--tab -c` → compact, `-c --indent 4` → 4 spaces, `--indent 4 -c` → compact, `-c --indent 0` → zero-indent multi-line. `cli_tests.blood` updated (the old `-c --indent 0` expectation was the bug) and extended with the `-c --tab` / `--tab -c` pair.

Tested on Linux x86_64, dev source `5fe4578751c9` + blood 0.0.19, on top of the earlier patches (verified by applying this diff with `patch -p1` to a copy of the round-6 tree: clean apply, `diff -r` identical afterward, rebuild ok):

- `blood check apps/bjq` ok; `blood lint` on the six touched files: 0 findings (besides the pre-existing `manual_for_else` advice at `builtins.blood:504`)
- `blood test apps/bjq`: `picked=243 executed=231 passed=243 failed=0 skipped=0 refused=0 cached=12` (35 s), including a new `language_tests.blood` test covering every case above
- The five repro commands from the issue all produce jq 1.8.2's output now; the `jq.test` corpus comparison stays at 538/550, since the 12 remaining blocks are the 11 deliberate depth-guard differences and the `fromjson` single-quoted-string message

```diff
--- a/apps/bjq/main.blood
+++ b/apps/bjq/main.blood
@@ -248,6 +248,7 @@
     }
     let show: Show = Show.Run
     let layout: Layout = Layout.Spaces { width: INDENT }
+    let compact_flag: bool = false
     let vars: Vec<Var> = Vec.new()
     let files: Vec<Input> = Vec.new()
     let arg_values: Vec<Value> = Vec.new()
@@ -267,10 +268,16 @@
             if show is .Run { show = Show.Version }
         } else if f == "build_configuration" {
             if show is .Run { show = Show.Build }
+        } else if f == "compact_output" {
+            compact_flag = true
         } else if f == "tab" {
             layout = Layout.Tabs
+            compact_flag = false
         } else if f == "indent" {
-            if show is .Run { layout = parse_indent(h.text ?? "")? }
+            if show is .Run {
+                layout = parse_indent(h.text ?? "")?
+                compact_flag = false
+            }
         } else if f == "args_flag" { kind = .Arg }
         else if f == "jsonargs_flag" { kind = .JsonArg }
         else if f == "arg_bind" {
@@ -322,7 +329,7 @@
     let libraries: Vec<std.path.OsPath> = []
     for dir in r.library_path { libraries.push(module_path(dir)) }
     Cli {
-        compact: r.compact_output,
+        compact: compact_flag,
         // jq's -j is -r without the newline: strings leave their quotes behind too.
         raw: r.raw_output || r.join_output || r.raw_output0,
         join: r.join_output,
--- a/apps/bjq/query/primary.blood
+++ b/apps/bjq/query/primary.blood
@@ -511,6 +511,17 @@
             }
             let value = parse_stages(mut p, .Member)?
             entries.push(Entry { key: Key.Expr { node }, value })
+        } else if c == 64u8 {
+            let node: NodeId = parse_format(mut p)?
+            p.skip()
+            if p.eat(58u8) {
+                let value: NodeId = parse_stages(mut p, .Member)?
+                entries.push(Entry { key: Key.Expr { node }, value })
+            } else {
+                let id: NodeId = p.add(Node.Identity)
+                let field: NodeId = p.add(Node.DynIndex { target: id, key: node, optional: false })
+                entries.push(Entry { key: Key.Expr { node }, value: field })
+            }
         } else if c == 36u8 {
             p.at = p.at + 1u64
             let name: str = p.word().clone()
--- a/apps/bjq/stdlib/collections_dates.blood
+++ b/apps/bjq/stdlib/collections_dates.blood
@@ -439,35 +439,9 @@
     }
 }
 
-priv fn todate_into(input: Value, mut out: buf<Value>) fails { Fault } {
-    match input {
-        Value.Number { value } => {
-            let secs_f: f64 = text_f64(value.text);
-            if secs_f != secs_f || secs_f < -62135596800.0 || secs_f > 253402300799.0 {
-                fail runtime("the date's seconds are out of range")
-            }
-            let secs: i64 = secs_f.to_i64();
-            let days: i64 = std.i64.div_floor(secs, 86400i64);
-            let rem: i64 = std.i64.rem_floor(secs, 86400i64);
-            let y: i64 = 0i64;
-            let mo: i64 = 0i64;
-            let d: i64 = 0i64;
-            civil_from_days(days, mut y, mut mo, mut d);
-            let b: std.bytes.Bytes = std.bytes.Bytes.with_capacity(24u64);
-            push_pad4(mut b, y);
-            b.push_byte(45u8);
-            push_pad2(mut b, mo);
-            b.push_byte(45u8);
-            push_pad2(mut b, d);
-            b.push_byte(84u8);
-            push_pad2(mut b, rem / 3600i64);
-            b.push_byte(58u8);
-            push_pad2(mut b, rem % 3600i64 / 60i64);
-            b.push_byte(58u8);
-            push_pad2(mut b, rem % 60i64);
-            b.push_byte(90u8);
-            out.push(Value.Str { value: (b).to_str() ?? "" })
-        },
-        other => fail runtime("${value_noun(other)} is not a number of seconds"),
-    }
+/// `todate` is jq's `todateiso8601`, i.e. `strftime("%Y-%m-%dT%H:%M:%SZ")`: it accepts seconds or
+/// a broken-down array and reports jq's strftime errors ("strftime/1 requires parsed datetime
+/// inputs") for anything else. Years past 9999 print with five digits as glibc's strftime does.
+priv fn todate_into(input: Value, mut out: buf<Value>) needs { QueryHost } fails { Fault } {
+    out.push(time_apply(Builtin.Strftime, input, Value.Str { value: "%Y-%m-%dT%H:%M:%SZ" })?)
 }
--- a/apps/bjq/cli_tests.blood
+++ b/apps/bjq/cli_tests.blood
@@ -229,9 +229,16 @@
         // jq's --indent 0 is a multi-line document with no indentation -- not -c's one line.
         let (c0, o0, _) = cli_text(json, ["--indent", "0", "."])?
         assert c0 == 0u8 && o0 == "{\n\"a\": [\n1\n],\n\"b\": 2\n}\n"
-        // ... and -c is still the one-line layout.
+        // jq applies -c, --tab and --indent in command-line order: a later layout flag undoes
+        // -c, and a later -c makes the output compact again.
         let (cc, oc, _) = cli_text(json, ["-c", "--indent", "0", "."])?
-        assert cc == 0u8 && oc == "{\"a\":[1],\"b\":2}\n"
+        assert cc == 0u8 && oc == o0
+        let (cm, om, _) = cli_text(json, ["--indent", "0", "-c", "."])?
+        assert cm == 0u8 && om == "{\"a\":[1],\"b\":2}\n"
+        let (ct, ot, _) = cli_text("[1]", ["-c", "--tab", "."])?
+        assert ct == 0u8 && ot == "[\n\t1\n]\n"
+        let (tc, o2, _) = cli_text("[1]", ["--tab", "-c", "."])?
+        assert tc == 0u8 && o2 == "[1]\n"
         let (c4, o4, _) = cli_text(json, ["--indent", "4", "."])?
         assert c4 == 0u8 && o4 == "{\n    \"a\": [\n        1\n    ],\n    \"b\": 2\n}\n"
         // The last of --tab/--indent wins, in either order.
--- a/apps/bjq/stdlib_tests.blood
+++ b/apps/bjq/stdlib_tests.blood
@@ -282,10 +282,13 @@
     assert days_from_civil(0, 1, 1) == -719528
     assert days_from_civil(-1, 12, 31) == -719529
     assert days_from_civil(2024, 2, 29) - days_from_civil(2024, 2, 28) == 1
-    assert run_filter("-62135596800 | todate", "null", true)? == "\"0001-01-01T00:00:00Z\""
+    // jq's todate is strftime("%Y-%m-%dT%H:%M:%SZ"): %Y is not zero-padded below 1000 and
+    // glibc formats years outside 0000..9999 instead of refusing them.
+    assert run_filter("-62135596800 | todate", "null", true)? == "\"1-01-01T00:00:00Z\""
     assert run_filter("253402300799 | todate", "null", true)? == "\"9999-12-31T23:59:59Z\""
-    assert refuses("todate", "-62135596801")
-    assert refuses("todate", "253402300800")
+    assert run_filter("-62135596801 | todate", "null", true)? == "\"0-12-31T23:59:59Z\""
+    assert run_filter("253402300800 | todate", "null", true)? == "\"10000-01-01T00:00:00Z\""
+    assert refuses("todate", "\"x\"")
 }
 
 test "diagnostics pass their input through while halt carries its status" {
--- a/apps/bjq/language_tests.blood
+++ b/apps/bjq/language_tests.blood
@@ -947,6 +947,33 @@
     check_eval(GAP_CASES)?
     check_faults(URID_BAD) { k => k is .Runtime }
 }
+
+/// `todate` is jq's `strftime("%Y-%m-%dT%H:%M:%SZ")` (seconds or broken-down array), and
+/// `{@fmt "...": v}` is a format string in object-key position, as jq's grammar allows.
+priv const JQ427_CASES: [(str, str, str); 13] = [
+    ("todate", "1700000000", "\"2023-11-14T22:13:20Z\""),
+    ("gmtime | todate", "1700000000", "\"2023-11-14T22:13:20Z\""),
+    ("todate", "253402300800", "\"10000-01-01T00:00:00Z\""),
+    ("todate", "[]", "\"1899-12-31T00:00:00Z\""),
+    ("todate", "[2024,2,15]", "\"2024-03-15T00:00:00Z\""),
+    ("todate", "[2024,13,1]", "\"2025-02-01T00:00:00Z\""),
+    ("todate", "-62135596800", "\"1-01-01T00:00:00Z\""),
+    ("{@base64 \"k\":3}", "null", "{\"k\":3}"),
+    ("{@uri \"a b\":3}", "null", "{\"a b\":3}"),
+    ("{@base64 \"a\\(1)b\":3}", "null", "{\"aMQ==b\":3}"),
+    ("{@nope \"x\":1}", "null", "{\"x\":1}"),
+    ("{@base64 \"k\"}", "{\"k\":5}", "{\"k\":5}"),
+    ("{@base64 \"a\\(1)b\"}", "null", "{\"aMQ==b\":null}"),
+]
+priv const JQ427_BAD: [(str, str); 4] = [
+    ("todate", "\"x\""),
+    ("todate", "null"),
+    ("todate", "true"),
+    ("todate", "1e18"),
+]
+test "todate matches jq strftime on arrays and years past 9999, and format strings work as object keys" {
+    check_eval(JQ427_CASES)?
+    check_faults(JQ427_BAD) { k => k is .Runtime }
 }
 
 /// jq's @sh escapes single quotes as '\'' and NUL as \0; other control bytes pass through verbatim.
```
