Four of the remaining jq 1.8.2 gaps in `apps/bjq` — `@urid`, `_strindices`, the `bsearch` type error and the 30-byte value preview in type errors — are fixed by the patch below. Found by running jq 1.8.2's own `tests/jq.test` against a dev build (`5fe4578751c9`, with the #2538/#2539 and #2517 patches in the same tree): 22 of 550 blocks differed before this patch, 12 after.

Changes:

- **`@urid`** (`query.blood` `Formatter.Urid`, `query/primary.blood` name parsing, `builtins/formats.blood` `push_urid`/`hex_nibble`): percent-decodes the `tostring`'d input; a malformed `%XX` escape or a non-UTF-8 result fails with jq's `string ("…") is not a valid uri encoding`. Valid input, `123 | @urid` → `"123"`, `true | @urid` → `"true"` match.
- **`_strindices/1`** (`query.blood` Builtin + `EXTENSIONS`, `builtin_name` → `_strindices`, `stdlib/collections_dates.blood` `strindices_value`, `builtins.blood` dispatch): jq's internal C builtin, callable but hidden from `builtins` (still 226 entries); overlapping Unicode-scalar offsets via the existing `string_indices`; jq's `type_error` texts (`number (123) cannot be searched, as it is not a string`, `number (123) is not a string`).
- **`bsearch` on a non-array input**: `type_error(input, "cannot be searched from")` — `string ("aa") cannot be searched from` — instead of the indexing error (the case noted by @Priyansh4444 in the comments above).
- **Type-error value previews**: `describe()` passed a 14-byte limit; jq's `type_error` hands a 30-byte buffer to `jv_dump_string_trunc`, which keeps 29 bytes (25 + `...` + closing delimiter for strings/arrays/objects, 26 + `...` otherwise, UTF-8-backtracked). Using 29 fixes `string ("very-long-long-long-long...")`, the multibyte-string cases (e.g. `"xxxx☆☆☆☆☆☆..."`), and full short objects like `{"a":{"b":{"c":33}}}`; the `have_decnum` big-number comparison block passes as a side effect.

Not touched here: jq's depth guards (the 11 "Path too deep" / "… too deep" / `<skipped: too deep>` blocks) differ deliberately because bjq supports deeper values, and `fromjson` on `{'a': 123}` prints `Invalid numeric literal …` instead of jq's `Invalid string literal; expected ", but got ' …`. The `todate`-on-array, `@format`-as-object-key and `--tab` items listed here are also not in this patch.

Tested on Linux x86_64, dev source `5fe4578751c9` + blood 0.0.19 (tree also carrying the #2538/#2539 date and #2517 `walk` patches):

- `blood check apps/bjq` ok; `blood lint` on the touched files: 0 findings (besides the pre-existing `manual_for_else` advice at `builtins.blood:504`)
- `blood test apps/bjq`: `picked=242 executed=230 passed=242 failed=0 skipped=0 refused=0 cached=12` (35 s), including a new test in `language_tests.blood` ("formatter @urid, _strindices, bsearch type error and 30-byte previews match jq") covering every case above
- jq.test comparison of bjq 0.1.2 vs jq 1.8.2 on the same program/input pairs: 528/550 → **538/550** identical

```diff
--- a/apps/bjq/query.blood
+++ b/apps/bjq/query.blood
@@ -200,7 +200,7 @@
 
 /// The `@name` formatters.
 @derive(Copy)
-priv enum Formatter { Text, Json, Html, Uri, Csv, Tsv, Sh, Base64, Base64d }
+priv enum Formatter { Text, Json, Html, Uri, Urid, Csv, Tsv, Sh, Base64, Base64d }
 
 @derive(Copy)
 priv enum BinOp { Add, Sub, Mul, Div, Mod, Eq, Ne, Lt, Le, Gt, Ge, And, Or, Alt }
@@ -452,6 +452,7 @@
     HaveLiteralNumbers,
     Toboolean,
     Trimstr,
+    StrIndices,
 }
 
 @derive(Copy)
@@ -688,9 +689,10 @@
     Spec { kind: .Builtins, arity: 0 },
 ]
 
-priv const EXTENSIONS: [Spec; 2] = [
+priv const EXTENSIONS: [Spec; 3] = [
     Spec { kind: .LeafPaths, arity: 0 },
     Spec { kind: .RecurseDown, arity: 0 },
+    Spec { kind: .StrIndices, arity: 1 },
 ]
 
 priv fn find_builtin(name: str, count: u64) -> Option<Builtin> {
@@ -709,5 +711,6 @@
     if kind is Builtin.InStream { "IN" }
     else if kind is Builtin.IndexStream { "INDEX" }
     else if kind is Builtin.JoinIndex { "JOIN" }
+    else if kind is Builtin.StrIndices { "_strindices" }
     else { kind.name() }
 }
--- a/apps/bjq/query/primary.blood
+++ b/apps/bjq/query/primary.blood
@@ -415,6 +415,7 @@
         else if w == "json" { .Some(Formatter.Json) }
         else if w == "html" { .Some(Formatter.Html) }
         else if w == "uri" { .Some(Formatter.Uri) }
+        else if w == "urid" { .Some(Formatter.Urid) }
         else if w == "csv" { .Some(Formatter.Csv) }
         else if w == "tsv" { .Some(Formatter.Tsv) }
         else if w == "sh" { .Some(Formatter.Sh) }
--- a/apps/bjq/builtins/formats.blood
+++ b/apps/bjq/builtins/formats.blood
@@ -29,6 +29,7 @@
             std.enc.push_percent(mut s, text_of(v), std.enc.PercentSet.Component)
             out.push_str(s)
         },
+        Formatter.Urid => push_urid(mut out, text_of(v))?,
         Formatter.Base64 => {
             let raw: Vec<u8> = std.bytes.of_str(text_of(v))
             let s: str = ""
@@ -42,6 +43,53 @@
     }
 }
 
+/// `@urid` (jq 1.8): percent-decode the tostring'd input, then require valid UTF-8. jq reports a
+/// type error on the tostring'd input for a malformed `%XX` escape or a non-UTF-8 result.
+priv fn hex_nibble(b: u8) -> Option<u8> {
+    if 48u8 <= b && b <= 57u8 { .Some(b - 48u8) }
+    else if 97u8 <= b && b <= 102u8 { .Some(b - 87u8) }
+    else if 65u8 <= b && b <= 70u8 { .Some(b - 55u8) }
+    else { .None }
+}
+
+priv fn push_urid(mut out: std.bytes.Bytes, s: str) fails { Fault } {
+    let decoded: buf<u8> = std.buf.new<u8>()
+    let i: u64 = 0u64
+    let bad: bool = false
+    while i < s.len {
+        let c: u8 = s.byte(i)
+        if c != 37u8 {
+            decoded.push(c)
+            i = i + 1u64
+        } else {
+            if i + 2u64 >= s.len { bad = true; break }
+            match hex_nibble(s.byte(i + 1u64)) {
+                .Some(hi) => match hex_nibble(s.byte(i + 2u64)) {
+                    .Some(lo) => {
+                        decoded.push((hi << 4) | lo)
+                        i = i + 3u64
+                    },
+                    .None => { bad = true; break },
+                },
+                .None => { bad = true; break },
+            }
+        }
+    }
+    let valid: Option<str> = if bad {
+        .None
+    } else {
+        try {
+            Option.Some { value: std.text.from_utf8_slice(decoded.view_of())? }
+        } catch {
+            std.Malformed { .. } => .None,
+        }
+    }
+    let .Some(text) = valid else {
+        fail runtime("${describe(Value.Str(s.clone()))} is not a valid uri encoding")
+    }
+    out.push_str(text)
+}
+
 /// `@base64d` matching jq's decoder: stops at the first `=`, accepts unpadded input (JWTs) and
 /// non-zero unused tail bits, rejects a single leftover digit as "trailing base64 byte found",
 /// and turns non-UTF-8 bytes into U+FFFD.
--- a/apps/bjq/value/access.blood
+++ b/apps/bjq/value/access.blood
@@ -38,7 +38,7 @@
 /// jq formats operands in arithmetic errors into a 15-byte C buffer including
 /// the terminator. The resulting sentence is also the value a catch receives.
 priv fn describe(v: Value) -> str {
-    "${type_name(v)} (${preview_json(v, 14)})"
+    "${type_name(v)} (${preview_json(v, 29)})"
 }
 
 /// Leave room for an ellipsis and the closing delimiter. `limit` excludes
--- a/apps/bjq/stdlib/collections_dates.blood
+++ b/apps/bjq/stdlib/collections_dates.blood
@@ -179,10 +179,7 @@
             };
             num_value(at)
         },
-        other => {
-            empty_indexable(other)?;
-            num_value(-1)
-        },
+        other => fail runtime("${describe(other)} cannot be searched from"),
     }
 }
 
@@ -224,6 +221,24 @@
     }
 }
 
+/// jq's `_strindices` C builtin: every occurrence (overlapping) as Unicode scalar offsets, with
+/// jq's type_error text on whichever operand is not a string.
+priv fn strindices_value(input: Value, arg: Value) -> Value fails { Fault } {
+    let hay: str = match input {
+        Value.Str { value } => value,
+        other => fail runtime("${describe(other)} cannot be searched, as it is not a string"),
+    }
+    let needle: str = match arg {
+        Value.Str { value } => value,
+        other => fail runtime("${describe(other)} is not a string"),
+    }
+    let hits: Vec<u64> = Vec.new()
+    string_indices(hay, needle, mut hits)
+    let items: buf<Value> = std.buf.new<Value>()
+    for hit in hits { items.push(num_value(hit.to_i64())) }
+    list_of(move items)
+}
+
 /// True iff every element is a flat scalar with strictly transitive, reflexive `value_eq`
 /// (excludes computed `+` numbers whose `f64` rounding is non-transitive against exact decimals,
 /// `NaN`, and nested containers).
--- a/apps/bjq/builtins.blood
+++ b/apps/bjq/builtins.blood
@@ -267,6 +267,7 @@
         .Nth => subscript(input, arg)?,
         .Join => join_value(input, arg)?,
         .Bsearch => bsearch(input, arg)?,
+        .StrIndices => strindices_value(input, arg)?,
         .Indices | .Index | .Rindex => search_value(op, input, arg)?,
         .Strptime | .Strftime | .Strflocaltime => time_apply(op, input, arg)?,
         .Flatten => flattened(input, flatten_depth(input, arg)?)?,
--- a/apps/bjq/language_tests.blood
+++ b/apps/bjq/language_tests.blood
@@ -919,6 +919,33 @@
     check_null(FMT_NULL)?
 }
 
+/// `@urid` (jq 1.8) percent-decodes; `_strindices` is jq's internal string-index builtin;
+/// type errors keep jq's 30-byte value preview and bsearch's "cannot be searched from".
+priv const GAP_CASES: [(str, str, str); 14] = [
+    ("@urid", "\"%CE%BC\"", "\"μ\""),
+    ("@urid", "\"%61%62\"", "\"ab\""),
+    ("@urid", "123", "\"123\""),
+    ("@urid", "true", "\"true\""),
+    ("\"a%2Fb\" | @urid", "null", "\"a/b\""),
+    ("_strindices(\"aa\")", "\"aaa\"", "[0,1]"),
+    ("_strindices(\"bc\")", "\"abcabc\"", "[1,4]"),
+    ("_strindices(\"\")", "\"abc\"", "[]"),
+    ("try _strindices(\"abc\") catch .", "123", "\"number (123) cannot be searched, as it is not a string\""),
+    ("try _strindices(123) catch .", "\"abc\"", "\"number (123) is not a string\""),
+    ("try (\"aa\" | bsearch(0)) catch .", "null", "\"string (\\\"aa\\\") cannot be searched from\""),
+    ("try (-.) catch .", "\"very-long-long-long-long-string\"", "\"string (\\\"very-long-long-long-long...\\\") cannot be negated\""),
+    ("try (.-.) catch .", "\"very-long-long-long-long-string\"", "\"string (\\\"very-long-long-long-long...\\\") and string (\\\"very-long-long-long-long...\\\") cannot be subtracted\""),
+    ("try join(\",\") catch .", "[\"1\",\"2\",{\"a\":{\"b\":{\"c\":33}}}]", "\"string (\\\"1,2,\\\") and object ({\\\"a\\\":{\\\"b\\\":{\\\"c\\\":33}}}) cannot be added\""),
+]
+priv const URID_BAD: [(str, str); 4] = [
+    ("@urid", "\"%\""),
+    ("@urid", "\"%zz\""),
+    ("@urid", "\"%C3\""),
+    ("@urid", "\"a%FFb\""),
+]
+test "formatter @urid, _strindices, bsearch type error and 30-byte previews match jq" {
+    check_eval(GAP_CASES)?
+    check_faults(URID_BAD) { k => k is .Runtime }
 }
 
 /// jq's @sh escapes single quotes as '\'' and NUL as \0; other control bytes pass through verbatim.
```
