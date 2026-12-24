**Tool & version**
`bgrep 0.1.9`, built from `dev` 37a6a134 with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
printf 'foo\nxfoo\n' | bgrep --no-config '\b{start}foo'                       # foo, exit 0
printf 'foo\nxfoo\n' | bgrep --no-config --engine auto '\b{start}foo'         # nothing, exit 1
printf 'foo\nxfoo\n' | bgrep --no-config --auto-hybrid-regex '\b{start}foo'   # nothing, exit 1
```

**Expected vs actual**
- Expected: `foo` and exit 0 from all three, as `rg 16.0.0` prints.
- Actual: the two auto forms report no match, with no error. The other named boundaries (`\b{end}`, `\b{start-half}`, `\b{end-half}`) are affected too.

**Cause**

Auto should use PCRE2 only for patterns the default engine can't take. `needs_pcre_scan_mode` in `pkg/regex/pcre/scan.blood` skips just the two bytes `\b`, sees `{start}`, decides that isn't a valid quantifier, and sends the pattern to PCRE2, which reads it differently. The patch skips the whole named boundary.

**Tested**

- About 4,500 random patterns against `rg 16.0.0`: 877 differed before, 0 after.
- `blood test pkg/regex`: 396 of 396. The extended test fails without the source change.
- `blood test apps/bgrep`: 447 of 449, with the same 2 failures on unpatched code. I ran as root, which probably explains the unreadable-file test.

Not covered: `\p{...}` seems to be sent to PCRE2 for the same reason, so `--engine auto '(?x) \<\p{Lu}'` still finds nothing.

**Patch**

```diff
--- a/pkg/regex/pcre/scan.blood
+++ b/pkg/regex/pcre/scan.blood
@@ -580,6 +580,15 @@
                     let d: u8 = pattern.byte(i + 2)
                     if (d >= '0' && d <= '9') || d == '+' || d == '-' || d == '{' || d == '<' || d == '\'' { return (true, saw_nested) }
                 }
+                if nb == 'b' && i + 2 < n && pattern.byte(i + 2) == '{' {
+                    // Rust's named boundaries: `\b{start}`, `\b{end-half}` and so on.
+                    let j: u64 = i + 3
+                    while j < n && ((pattern.byte(j) >= 'a' && pattern.byte(j) <= 'z') || pattern.byte(j) == '-') { j += 1 }
+                    if j > i + 3 && j < n && pattern.byte(j) == '}' {
+                        i = j + 1
+                        continue
+                    }
+                }
                 if explicit_pcre && nb == '0' && i + 2 < n {
                     let d: u8 = pattern.byte(i + 2)
                     if d >= '0' && d <= '7' { return (true, saw_nested) }
--- a/pkg/regex/regex_pcre_tests.blood
+++ b/pkg/regex/regex_pcre_tests.blood
@@ -43,6 +43,10 @@
     assert !needs_pcre("\\(?=foo\\)")
     assert !needs_pcre("\\\\1")
     assert !needs_pcre("foo\\0bar")
+    assert !needs_pcre("\\b{start}foo\\b{end}")
+    assert !needs_pcre("\\b{start-half}foo\\b{end-half}")
+    assert needs_pcre("\\b{start}(a)\\1")
+    assert pcre_only_semantics("\\b{start}foo")
     assert !needs_pcre("[\\1(?=a)(?!b)(?<=c)(?<!d)]")
     assert !needs_pcre("[]\\1(?=a)]")
     assert !needs_pcre("[^]\\1(?=a)]")
```
