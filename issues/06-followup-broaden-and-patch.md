Follow-up after reading jq 1.8.2's `jv2tm()`: the difference is broader than array length. jq fills absent fields with zero (year 0 = 1900) and then calls `timegm()` — or `mktime()` for the localtime variants — to normalize the struct in place, so out-of-range fields roll over and `tm_wday`/`tm_yday` are recomputed. jq 1.7.1 returned the raw fields; the normalization arrived with jq 1.8's timezone work ("Populate timezone data when formatting time", #3203/#3264/#3323), which is why the test on `dev` is still named "jq 1.7.1 trusts all eight strftime fields…".

jq 1.8.2 vs bjq (dev 0.1.2), 8-field arrays with out-of-range fields:

| filter | jq 1.8.2 | bjq |
| --- | --- | --- |
| `[2020,13,1,0,0,0,0,0] \| strftime("%F %a %b %j")` | `"2021-02-01 Mon Feb 032"` | `"2020-14-01 Sun ? 001"` |
| `[2020,0,1,0,0,0,9,999] \| strftime("%a %j")` | `"Wed 001"` | `"? 1000"` |
| `[2020,0,1,25,61,61,0,0] \| strftime("%F %T")` | `"2020-01-02 02:02:01"` | `"2020-01-01 25:61:61"` |
| `[500,0,-1,0,0,0,0,-2] \| strftime("%C\|%02C\|%e\|%j")` | `"4\|04\|30\|364"` | `"5\|05\|-1\|-01"` |
| `[2024,2,15] \| strftime("%A %j")` | `"Friday 075"` | rc 5 `strftime/1 requires parsed datetime inputs` |

Suggested patch (the `time_apply` hunk is the empty-format fix filed separately as #2539). It replaces the `< 8` rejection with zero-filled defaults and normalizes through the existing `checked_civil(civil_epoch(raw))`, and updates the jq-1.7.1 assertions in `builtins_tests.blood` to jq 1.8.2's answers.

Tested on Linux x86_64, dev source at `5fe4578751c9` + blood 0.0.19:

- `blood check apps/bjq` ok, `blood lint` on both files: 0 findings
- `blood test apps/bjq`: `picked=240 executed=236 passed=240 failed=0 skipped=0 refused=0 cached=4`
- with the patch every case in the tables above matches jq 1.8.2 (the only date probe of mine still differing is `[2024,2,15] | todate`, which is the array-input `todate` gap in #427)

```diff
--- a/apps/bjq/jq_stdlib/math_time.blood
+++ b/apps/bjq/jq_stdlib/math_time.blood
@@ -373,14 +373,15 @@
     }
 }
 
-/// jq requires eight numeric fields. Formatting trusts even inconsistent
-/// weekday/year-day values; only conversion to epoch seconds normalizes them.
-/// Guard all float-to-integer conversions and all name table lookups.
+/// jq zips tm with the array, filling absent fields with zero (year 0 is
+/// 1900), then calls timegm() to normalize the struct in place: out-of-range
+/// months, days and times roll over and wday/yday are recomputed. Guard
+/// float-to-integer conversions, the year range and the name table lookups.
 priv fn civil_of_array(v: Value) -> Option<CivilTime> fails { Fault } {
     let .List { items } = v else { return .None }
-    if items.len() < 8 { return .None }
-    let nums: [i64; 8] = [0i64; 8]
-    for i in 0..8u64 {
+    let nums: [i64; 8] = [1900i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64]
+    let count: u64 = if items.len() > 8u64 { 8u64 } else { items.len() }
+    for i in 0..count {
         let .Number(n) = items.get(i) else { return .None }
         let .Some(field) = field_in_i32(text_f64(n.text)) else {
             fail runtime("error converting number of seconds since epoch to datetime")
@@ -390,10 +391,11 @@
     if !year_in_range(nums[0]) {
         fail runtime("error converting number of seconds since epoch to datetime")
     }
-    .Some(CivilTime {
+    let raw = CivilTime {
         y: nums[0], mo: nums[1], d: nums[2], hh: nums[3],
         mm: nums[4], ss: nums[5], wday: nums[6], yday: nums[7],
-    })
+    }
+    checked_civil(civil_epoch(raw))
 }
 
 priv fn civil_epoch(c: CivilTime) -> i64 {
@@ -602,7 +604,7 @@
     }
     let end = std.bytes.find_byte(fmt, 0, fmt.len(), 0)
     let text = format_civil(c, fmt[..end])
-    if text.len() == 0 { fail runtime("${name}/1: unknown system failure") }
+    if text.len() == 0 && end > 0u64 { fail runtime("${name}/1: unknown system failure") }
     .Str(move text)
 }
 
--- a/apps/bjq/builtins_tests.blood
+++ b/apps/bjq/builtins_tests.blood
@@ -92,16 +92,16 @@
     }
 }
 
-test "jq 1.7.1 trusts all eight strftime fields and bounds-checks the tables" {
-    assert r2_msg("[1970,0,1,0,0,0] | strftime(\"%A %j\")", "null") == "strftime/1 requires parsed datetime inputs"
+test "jq 1.8.2 fills absent strftime fields with zero and normalizes like timegm" {
+    assert r2_run("[1970,0,1,0,0,0] | strftime(\"%A %j\")", "null")? == "\"Thursday 001\""
     assert r2_run("[1970,0,1,0,0,0,4,0] | strftime(\"%A %j\")", "null")? == "\"Thursday 001\""
-    assert r2_run("[2020,13,1,0,0,0,0,0] | strftime(\"%F %a %b %j\")", "null")? == "\"2020-14-01 Sun ? 001\""
-    assert r2_run("[2020,0,1,0,0,0,9,999] | strftime(\"%a %j\")", "null")? == "\"? 1000\""
-    assert r2_run("[2020,0,1,25,61,61,0,0] | strftime(\"%F %T\")", "null")? == "\"2020-01-01 25:61:61\""
+    assert r2_run("[2020,13,1,0,0,0,0,0] | strftime(\"%F %a %b %j\")", "null")? == "\"2021-02-01 Mon Feb 032\""
+    assert r2_run("[2020,0,1,0,0,0,9,999] | strftime(\"%a %j\")", "null")? == "\"Wed 001\""
+    assert r2_run("[2020,0,1,25,61,61,0,0] | strftime(\"%F %T\")", "null")? == "\"2020-01-02 02:02:01\""
     assert r2_run("[-1,0,1,0,0,0,0,0] | strftime(\"%D %y %Y\")", "null")? == "\"01/01/99 99 -1\""
     assert r2_run("[-100,0,1,0,0,0,0,0] | strftime(\"%D %Y\")", "null")? == "\"01/01/00 -100\""
     assert r2_run("\"bad\" | strftime(empty)", "null")? == ""
-    assert r2_msg("0 | strftime(\"\")", "null") == "strftime/1: unknown system failure"
+    assert r2_run("0 | strftime(\"\")", "null")? == "\"\""
     assert r2_fault("[1970,0,1,0,0,0] | strftime(1)", "null").kind is FaultKind.Runtime
     assert r2_msg("[1969,11,31,23,59,59,3,364] | mktime", "null") == "invalid gmtime representation"
 }
@@ -114,7 +114,7 @@
     assert r2_run(r#"0 | strftime("%4d|%_4d|%-4d|%1j|%06Y|%5a|%09B|%12F|%3s")"#, "null")?
         == r#""0001|   1|   1|001|001970|  Thu|00January|  1970-01-01|  0""#
     assert r2_run(r#"[-1,0,1,0,0,0,0,0] | strftime("%05Y|%_5Y")"#, "null")? == r#""-0001|   -1""#
-    assert r2_run(r#"[500,0,-1,0,0,0,0,-2] | strftime("%C|%02C|%e|%j")"#, "null")? == r#""5|05|-1|-01""#
+    assert r2_run(r#"[500,0,-1,0,0,0,0,-2] | strftime("%C|%02C|%e|%j")"#, "null")? == r#""4|04|30|364""#
     assert r2_run(r#"0 | strftime("%-z|%_z|%4z")"#, "null")? == r#""+0|+   0|   +0000""#
 }
 
@@ -177,7 +177,7 @@
     assert r2_fault("[2020,0,1,0,0,1e18,0,0] | mktime", "null").kind is FaultKind.Runtime
     assert r2_msg("null | mktime", "null") == "mktime requires array inputs"
     assert r2_run("[2023,12,1,0,0,0,0,0] | mktime", "null")? == "1704067200"
-    assert r2_msg("[2020,13,1,0,0,0] | mktime", "null") == "mktime requires parsed datetime inputs"
+    assert r2_run("[2020,13,1,0,0,0] | mktime", "null")? == "1612137600"
     assert r2_run("[2020,13,1,0,0,0,0,0] | mktime", "null")? == "1612137600"
 }
 
```
