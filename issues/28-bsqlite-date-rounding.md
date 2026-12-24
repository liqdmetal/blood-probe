**Version**
`dev` at 37a6a134, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/bsqlite -o bsqlite
./bsqlite :memory: "select strftime('%f','2024-01-01','+26.2865 seconds'), strftime('%f','2024-01-01','-23.3855 seconds'), strftime('%f','2024-01-01','+19.7025 seconds'), strftime('%f','2024-01-01','-10.7375 seconds');"
./bsqlite :memory: "select julianday(2487256.9570662), julianday(530542.504943829);"
```

**Expected vs actual**

| query | bsqlite | SQLite 3.55.0 |
|---|---|---|
| 1 | `26.286 36.615 19.702 49.263` | `26.287 36.614 19.703 49.262` |
| 2 | `2487256.9570662035 530542.50494383113` | `2487256.9570662039 530542.50494383101` |

Low severity: 1 ms when the decimal is close to half a millisecond, and the last digit of `julianday()`. The second one still breaks equality with values that SQLite stored.

**Cause**

Both are in `pkg/bsqlite/functions/datetime.blood`:

1. `dt_parse_number` builds the fraction digit by digit with `scale *= 0.1` and rounds at each step. The first patch uses the package's correctly rounded `parse_f64_opt`.
2. `julianday()` and `strftime('%J')` compute `2440587.5 + ms / 86400000.0`, which rounds twice. SQLite divides the whole Julian millisecond count once. The second patch does that.

The patches are independent. Both add a test at the end of `datetime_tests.blood`, so applying both needs a trivial merge there. Both also apply on top of open PR #2507, which edits nearby code.

**Tested**

- About 4,000 generated date expressions against SQLite 3.55.0 with the first patch: 15 differed before, 0 after.
- `blood test pkg/bsqlite` at 13e6d06a: 1,622 of 1,622 with the first patch. With the second, 1,619 of 1,622; the other 3 hit the 30 s limit on a busy machine and pass when run alone.
- Each new test fails without its source change.

This doesn't cover every date difference. `strftime('%J')` keeps a separate last-digit error after the second patch: `strftime('%J', 3216139.6448)` gives `3216139.644799999`, and SQLite gives `3216139.6448`. That probably comes from its 16-digit formatting. Also, `unixepoch(x, 'unixepoch', 'subsec')` on some large real numbers is still 1 ms off.

**Patch 1: modifier parsing**

```diff
--- a/pkg/bsqlite/functions/datetime.blood
+++ b/pkg/bsqlite/functions/datetime.blood
@@ -422,7 +422,9 @@
             if esign < 0 { val /= factor } else { val *= factor }
         }
     }
-    .Some((if neg { 0.0 - val } else { val }, i))
+    // The digit loop above rounds at every step; the shared parser rounds once.
+    let exact: f64 = parse_f64_opt(s[start..i]) ?? val
+    .Some((if neg { 0.0 - exact } else { exact }, i))
 }
 
 /// Parses and applies a `±YYYY-MM-DD[ HH:MM[:SS[.fff]]]` (or 5-digit year `00000..=14712`)
--- a/pkg/bsqlite/functions/datetime_tests.blood
+++ b/pkg/bsqlite/functions/datetime_tests.blood
@@ -671,3 +671,9 @@
         b"'2100-04-01 08:00:00'",
     ])?
 }
+
+test "a decimal modifier is parsed with one rounding" {
+    assert_dt_row_at_zone(0, "SELECT strftime('%f', '2024-01-01', '+26.2865 seconds'), strftime('%f', '2024-01-01', '-23.3855 seconds'), strftime('%f', '2024-01-01', '+19.7025 seconds')", [
+        b"26.287", b"36.614", b"19.703",
+    ])?
+}
```

**Patch 2: julianday**

```diff
--- a/pkg/bsqlite/functions/datetime.blood
+++ b/pkg/bsqlite/functions/datetime.blood
@@ -6,6 +6,12 @@
 priv const DT_MS_DAY: i64 = 86_400_000
 priv const DT_MS_MIN: i64 = -210_866_760_000_000
 priv const DT_MS_MAX: i64 = 253_402_300_800_000
+/// The Julian day number of a Unix instant. SQLite divides the integral Julian
+/// milliseconds once; adding a rounded quotient to 2440587.5 rounds twice.
+priv fn dt_julian_day(ms: i64) -> f64 {
+    (ms - DT_MS_MIN).to_f64() / 86400000.0
+}
+
 priv const DT_DEFAULT_YMD: DtYmd = DtYmd { year: 2000, month: 1, day: 1 }
 priv const DT_MOD_DAYS: f64 = 5_400_000.0
 priv const DT_MOD_HOURS: f64 = 130_000_000.0
@@ -928,7 +934,7 @@
         else if s == 'U' { dt_push_uint(mut out, (doy + 6 - wd_sun) / 7, 2) }
         else if s == 's' { dt_push_uint(mut out, dt_div_floor(ms, 1000), 1) }
         else if s == 'J' {
-            let jd: f64 = 2440587.5 + ms.to_f64() / 86400000.0
+            let jd: f64 = dt_julian_day(ms)
             if jd < 0.0 { out.push_byte('-') }
             general_body(std.f64.abs(jd), 16, false, .Plain, mut out)
         }
@@ -1117,7 +1123,7 @@
     if f is .Time { return dt_computed_time(dt_parts(ms), sub, mut tmp)? }
     if f is .Datetime { return dt_computed_datetime(dt_parts(ms), sub, mut tmp)? }
     if f is .JulianDay {
-        return Val.Real(2440587.5 + ms.to_f64() / 86400000.0)
+        return Val.Real(dt_julian_day(ms))
     }
     if f is .UnixEpoch {
         if sub { return Val.Real(ms.to_f64() / 1000.0) }
--- a/pkg/bsqlite/functions/datetime_tests.blood
+++ b/pkg/bsqlite/functions/datetime_tests.blood
@@ -671,3 +671,9 @@
         b"'2100-04-01 08:00:00'",
     ])?
 }
+
+test "julianday divides the Julian milliseconds once" {
+    assert_dt_row_at_zone(0, "SELECT quote(julianday(2487256.9570662) = 2487256.957066204), quote(julianday(530542.504943829) = 530542.504943831), quote(julianday('1970-01-01'))", [
+        b"1", b"1", b"2440587.5",
+    ])?
+}
```
