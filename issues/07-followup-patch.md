Small fix for this one: `time_apply` treats any zero-length formatted result as a failure, but only a non-empty format can fail. jq tracks `fmt_not_empty = *fmt != '\0'`; here `end` is the index of the first NUL in the format, so the equivalent check is `end > 0`:

```diff
--- a/apps/bjq/jq_stdlib/math_time.blood
+++ b/apps/bjq/jq_stdlib/math_time.blood
@@ -602,7 +602,7 @@
     }
     let end = std.bytes.find_byte(fmt, 0, fmt.len(), 0)
     let text = format_civil(c, fmt[..end])
-    if text.len() == 0 { fail runtime("${name}/1: unknown system failure") }
+    if text.len() == 0 && end > 0u64 { fail runtime("${name}/1: unknown system failure") }
     .Str(move text)
 }
```

With that one line on a dev build (HEAD 5fe4578751c9 + blood 0.0.19, Linux x86_64), `0 | strftime("")`, `0 | strflocaltime("")`, `0 | gmtime | strftime("")`, `[2024,2,15,0,0,0,0,0] | strftime("")` all return `""` and match jq 1.8.2, while the overflow check still fires for non-empty formats. `blood check apps/bjq` ok, `blood test apps/bjq` passes 240/240 (with the `builtins_tests.blood:105` expectation for `0 | strftime("")` updated to `""`). The full patch (both fixes plus test updates) is in the comment on #2538.
