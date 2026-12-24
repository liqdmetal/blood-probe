Here is a patch. `-S` now folds only if the pattern has at least one literal and none of its literals is uppercase, as in ripgrep.

It changes three existing smart-case tests and the README line on purpose, because they described the old rule.

- Every row of the table above matches `rg 16.0.0`.
- Random patterns against `rg`: 1,277 of 18,994 cases differed before, 299 after, and 1 got worse. That one comes from how `--engine auto` picks its engine. The leftovers I looked at are other `-P` and auto-engine differences.
- `blood test apps/bgrep` on `dev` 13e6d06a: 447 of 449, with the same 2 failures on unpatched code (I ran as root). The changed tests fail without the source change.
- Applies cleanly to `dev` 37a6a134.

```diff
--- a/apps/bgrep/matching_tests.blood
+++ b/apps/bgrep/matching_tests.blood
@@ -1747,23 +1747,35 @@
     assert whole_out("foo\nxxx foo\nxxx bar\n", argv_opts(["-o", "^foo|bar"])?)? == "a.txt:1:foo\na.txt:3:bar\n"
 }
 
-test "smart-case disables folding for uppercase properties (\\p{Lu}, \\p{Lt}, \\P{Lu}) via regex.analyze" {
+test "smart-case folds on literals only: classes neither enable nor block folding" {
     assert !argv_opts(["-S", "[\\p{Lu}]"])?.ignore_case
     assert !argv_opts(["-S", "[\\p{Lt}]"])?.ignore_case
     assert !argv_opts(["-S", "[\\P{Lu}]"])?.ignore_case
-    assert !argv_opts(["-S", "[]\\p{Lu}]"])?.ignore_case
-    assert !argv_opts(["-S", "[^]\\p{Lu}]"])?.ignore_case
-    assert !argv_opts(["-S", "foo[\\p{Lu}]"])?.ignore_case
-    assert !argv_opts(["-S", "foo\\p{Lu}"])?.ignore_case
-    assert argv_opts(["-S", "[\\p{Ll}]"])?.ignore_case
+    // The leading `]` is a literal member.
+    assert argv_opts(["-S", "[]\\p{Lu}]"])?.ignore_case
+    assert argv_opts(["-S", "[^]\\p{Lu}]"])?.ignore_case
+    for pat in [r"foo[\p{Lu}]", r"foo\p{Lu}", r"foo[[:upper:]]", r"\p{Lu}|x", r"[\p{Lu}-]", r"[]\w]", r"\x61", r"\n", r"(?x: \w \. )", r"\p{Lu}{2}a", r"\b{start}x", r"\.", "é"] {
+        assert argv_opts(["-S", pat.clone()])?.ignore_case
+    }
+    for pat in [r"[\p{Ll}]", r"\p{Ll}", r"\pL", r"\P{Ll}", r"\w+\s\d", r"^.*$", r"\w{2,3}?", r"\b{start-half}\w", r"\<\w\>", r"[\w--\d]", r"[\w&&[^\d]]", r"(?P<name>\w)", r"(?<name>\w)", r"(?x) \w # note\n", r"(?i)\w", r"foo\x41", r"[A-z]", r"\p{Ll}É"] {
+        assert !argv_opts(["-S", pat.clone()])?.ignore_case
+    }
+    // One literal anywhere in the pattern set decides for the whole set.
+    assert argv_opts(["-S", "-e", r"\p{Ll}", "-e", "foo"])?.ignore_case
+    assert !argv_opts(["-S", "-e", r"\p{Ll}", "-e", r"\d"])?.ignore_case
+    assert !argv_opts(["-S", "-e", "foo", "-e", "Bar"])?.ignore_case
+    // PCRE2 keeps ripgrep's plain scan: no literal is needed, and property names count.
+    assert argv_opts(["-S", "-P", r"\w"])?.ignore_case
+    assert !argv_opts(["-S", "-P", r"foo\p{Lu}"])?.ignore_case
+    assert argv_opts(["-S", "--auto-hybrid-regex", "-e", r"\w(?=x)", "-e", r"\d"])?.ignore_case
     // POSIX bracket classes and `\\p{Uppercase}` compile and feed smart-case accurately.
     assert !argv_opts(["-S", "[\\p{Uppercase}]"])?.ignore_case
     assert !argv_opts(["-S", "[[:upper:]]"])?.ignore_case
-    assert argv_opts(["-S", "[[:lower:]]"])?.ignore_case
+    assert !argv_opts(["-S", "[[:lower:]]"])?.ignore_case
     assert whole_out("abc\nABC\né\nÉ\n", argv_opts(["-S", "[\\p{Uppercase}]"])?)? == "a.txt:2:ABC\na.txt:4:É\n"
     assert whole_out("abc\nABC\n", argv_opts(["-S", "[[:upper:]]"])?)? == "a.txt:2:ABC\n"
     assert whole_out("abc\nABC\n", argv_opts(["-s", "[[:lower:]]"])?)? == "a.txt:1:abc\n"
-    assert whole_out("abc\nABC\n", argv_opts(["-S", "[[:lower:]]"])?)? == "a.txt:1:abc\na.txt:2:ABC\n"
+    assert whole_out("abc\nABC\n", argv_opts(["-S", "[[:lower:]]"])?)? == "a.txt:1:abc\n"
     let bad_px: Options = argv_opts(["[[:bogus:]]"])?
     assert try { let _ = Engine.new(bad_px)?; false } catch { regex.Refused { .. } => true }
 
@@ -1773,12 +1785,13 @@
     assert whole_out("abc\n", argv_opts(["-S", "[\\p{Lu}]"])?)? == ""
     assert whole_out("ABC\n", argv_opts(["-S", "[\\p{Lu}]"])?)? == "a.txt:1:ABC\n"
     assert whole_out(sample, argv_opts(["-S", "-c", "[\\p{Lu}]"])?)? == "a.txt:2\n"
-    assert whole_out("fooA\nFOOA\nfooa\nFOOa\n", argv_opts(["-S", "foo\\p{Lu}"])?)? == "a.txt:1:fooA\n"
+    assert whole_out("fooA\nFOOA\nfooa\nFOOa\n", argv_opts(["-S", "foo\\p{Lu}"])?)? == "a.txt:1:fooA\na.txt:2:FOOA\na.txt:3:fooa\na.txt:4:FOOa\n"
+    assert whole_out("fooA\nabc\nABC\n", argv_opts(["-S", r"\P{Ll}"])?)? == "a.txt:1:fooA\na.txt:3:ABC\n"
 }
 
 test "smart-case matches rg 16.0.0 on inline (?i:...) uppercase literals" {
     assert !argv_opts(["-S", "(?i:FOO)bar"])?.ignore_case
-    assert argv_opts(["-S", "(?i)[\\p{Lu}]"])?.ignore_case
+    assert !argv_opts(["-S", "(?i)[\\p{Lu}]"])?.ignore_case
     assert !argv_opts(["-S", "(?i:foo)Bar"])?.ignore_case
     assert !argv_opts(["-S", "(?i:a(?-i:B))"])?.ignore_case
     assert whole_out("foobar\nFOObar\nFOOBAR\nfooBAR\n", argv_opts(["-S", "(?i:FOO)bar"])?)? == "a.txt:1:foobar\na.txt:2:FOObar\n"
--- a/apps/bgrep/output_tests.blood
+++ b/apps/bgrep/output_tests.blood
@@ -424,7 +424,7 @@
     assert !argv_opts(["-S", "Foo"])?.ignore_case
     assert argv_opts(["--smart-case", "foo\\s+"])?.ignore_case
     assert argv_opts(["-S", "foo\\D"])?.ignore_case
-    assert !argv_opts(["-S", "foo\\p{Lu}"])?.ignore_case
+    assert argv_opts(["-S", "foo\\p{Lu}"])?.ignore_case
     assert !argv_opts(["-S", "Foo\\p{Lu}"])?.ignore_case
     assert !argv_opts(["-S", "foo\\\\D"])?.ignore_case
     assert !argv_opts(["-S", "foo[A-Z]"])?.ignore_case
--- a/apps/bgrep/pattern.blood
+++ b/apps/bgrep/pattern.blood
@@ -1,4 +1,4 @@
-/// Smart-case uppercase literal scanning and multi-pattern regex combining/escaping for `bgrep`.
+/// Smart-case literal scanning and multi-pattern regex combining/escaping for `bgrep`.
 namespace bgrep
 
 /// Whether scalar `sc` is Unicode uppercase (`Lu`): its simple uppercase form is itself and
@@ -40,7 +40,42 @@
     false
 }
 
-/// One open group's `(?x)` whitespace/comment scope for [[regex_has_upper_literal]].
+/// The two facts ripgrep's `AstAnalysis` reads from a pattern for smart case: whether it names
+/// any literal scalar, and whether any of those is uppercase. Class names, assertions, group
+/// names and flag letters are neither.
+@derive(Copy)
+priv struct CaseFacts {
+    priv literal: bool = false,
+    priv upper: bool = false,
+}
+
+@inline
+priv fn CaseFacts.see(mut facts: CaseFacts, upper: bool) {
+    facts.literal = true
+    if upper { facts.upper = true }
+}
+
+/// Records the literal scalar at `at` and returns the next byte.
+@inline
+priv fn CaseFacts.see_at(mut facts: CaseFacts, pat: str, at: u64) -> u64 {
+    let (up, step) = scalar_is_upper(pat, at)
+    CaseFacts.see(mut facts, up)
+    at + step
+}
+
+/// The byte after the first `end` at or past `from`, else the pattern's length.
+@inline
+priv fn case_skip_past(pat: str, from: u64, end: u8) -> u64 {
+    let i: u64 = from
+    while i < pat.len && pat.byte(i) != end { i += 1 }
+    if i < pat.len { i + 1 } else { pat.len }
+}
+
+/// Whether `(?x)` drops `b` from the pattern.
+@inline
+priv fn case_x_space(b: u8) -> bool { b == ' ' || (b >= 9u8 && b <= 13u8) }
+
+/// One open group's `(?x)` whitespace/comment scope for [[case_facts]].
 @derive(Copy)
 priv struct CaseScope { priv x_mode: bool }
 
@@ -58,94 +93,79 @@
     (v, i, count)
 }
 
-/// Escapes that name a class, an assertion or a control character: never a literal scalar.
+/// Escapes that name a class or an assertion: never a literal scalar. The control escapes
+/// (`\n`, `\t`, ...) do name one.
 @inline
 priv fn case_names_no_literal(b: u8) -> bool {
     (b == 'd' || b == 'D' || b == 'w' || b == 'W' || b == 's' || b == 'S')
-        || (b == 'b' || b == 'B' || b == 'A' || b == 'z' || b == 'Z' || b == 'G' || b == 'K')
-        || (b == 'R' || b == 'X' || b == 'h' || b == 'H' || b == 'v' || b == 'V')
-        || (b == 'n' || b == 'r' || b == 't' || b == 'f' || b == 'a' || b == 'e')
-        || (b == 'N' || b == 'C' || (b >= '0' && b <= '9'))
+        || (b == 'b' || b == 'B' || b == 'A' || b == 'z' || b == '<' || b == '>')
 }
 
-/// One `\` escape at `at`: `(has_upper_literal, next_byte)`. Property names and class
-/// escapes name no literal; `\x`/`\u`/`\U` escapes and `\Q...\E` text are literals.
-priv fn case_escape_upper(pat: str, at: u64) -> (bool, u64) {
+/// One `\` escape at `at`: records its literal, if it names one, and returns the next byte.
+priv fn case_escape(pat: str, at: u64, mut facts: CaseFacts) -> u64 {
     let n: u64 = pat.len
-    if at + 1 >= n { return (false, n) }
+    if at + 1 >= n { return n }
     let b: u8 = pat.byte(at + 1)
-    if b == 'Q' {
-        let i: u64 = at + 2
-        while i < n {
-            if pat.byte(i) == '\\' && i + 1 < n && pat.byte(i + 1) == 'E' { return (false, i + 2) }
-            let (up, step) = scalar_is_upper(pat, i)
-            if up { return (true, i + step) }
-            i += step
-        }
-        return (false, n)
-    }
+    let braced: bool = at + 2 < n && pat.byte(at + 2) == '{'
     if b == 'p' || b == 'P' {
-        if at + 2 < n && pat.byte(at + 2) == '{' {
-            let i: u64 = at + 3
-            while i < n && pat.byte(i) != '}' { i += 1 }
-            return (false, if i < n { i + 1 } else { n })
-        }
-        return (false, if at + 3 < n { at + 3 } else { n })
+        if braced { return case_skip_past(pat, at + 3, '}') }
+        return if at + 2 < n { at + 2 + std.text.scalar_len(pat.byte(at + 2)) } else { n }
     }
     if b == 'x' || b == 'u' || b == 'U' {
-        let fixed: u64 = if b == 'x' { 2 } else if b == 'u' { 4 } else { 8 }
-        if at + 2 < n && pat.byte(at + 2) == '{' {
-            let (v, end, count) = case_hex_scalar(pat, at + 3, 8)
-            if count > 0 && end < n && pat.byte(end) == '}' {
-                return (scalar_is_upper_val(v), end + 1)
-            }
-            return (false, if end < n { end } else { n })
-        }
-        let (v, end, count) = case_hex_scalar(pat, at + 2, fixed)
-        return (count == fixed && scalar_is_upper_val(v), end)
-    }
-    if case_names_no_literal(b) { return (false, at + 2) }
-    let (up, step) = scalar_is_upper(pat, at + 1)
-    (up, at + 1 + step)
-}
-
-/// One `[...]` class at `at`: `(has_upper_literal, next_byte)`, where `next_byte` is past
-/// the closing `]` so a suppressed class still resumes outside it. Literal members count, while
-/// property names, POSIX classes and nested set classes name no literal.
-priv fn case_class_upper(pat: str, at: u64) -> (bool, u64) {
+        let digits: u64 = if braced || b == 'U' { 8 } else if b == 'u' { 4 } else { 2 }
+        let (v, end, _) = case_hex_scalar(pat, if braced { at + 3 } else { at + 2 }, digits)
+        CaseFacts.see(mut facts, scalar_is_upper_val(v))
+        return if braced { case_skip_past(pat, end, '}') } else { end }
+    }
+    if case_names_no_literal(b) {
+        // `\b{start}` and its kin name an assertion inside the braces.
+        return if b == 'b' && braced { case_skip_past(pat, at + 3, '}') } else { at + 2 }
+    }
+    CaseFacts.see_at(mut facts, pat, at + 1)
+}
+
+/// One `[...]` class at `at`, nested classes included. Members and range endpoints are literals;
+/// `\p{...}`, `\w`, `[:posix:]` and the `&&`/`--`/`~~` operators are not. Returns the byte past the
+/// closing `]`.
+priv fn case_class(pat: str, at: u64, x_mode: bool, mut facts: CaseFacts) -> u64 {
     let n: u64 = pat.len
-    let i: u64 = at + 1
-    let depth: u64 = 1
-    let found: bool = false
-    if i < n && pat.byte(i) == '^' { i += 1 }
-    if i < n && pat.byte(i) == ']' { i += 1 }
+    let i: u64 = at
+    let depth: u64 = 0
     while i < n {
         let c: u8 = pat.byte(i)
+        let next: u8 = if i + 1 < n { pat.byte(i + 1) } else { 0u8 }
         if c == '\\' {
-            let (up, next) = case_escape_upper(pat, i)
-            if up { found = true }
-            i = next
+            i = case_escape(pat, i, mut facts)
+        } else if c == '[' && depth > 0 && next == ':' {
+            i = case_skip_past(pat, i, ']')
         } else if c == '[' {
-            let inner: u8 = if i + 1 < n { pat.byte(i + 1) } else { 0u8 }
-            if inner == ':' || inner == '.' || inner == '=' {
-                let j: u64 = i + 2
-                while j + 1 < n && !(pat.byte(j) == inner && pat.byte(j + 1) == ']') { j += 1 }
-                i = if j + 1 < n { j + 2 } else { n }
-            } else {
-                depth += 1
+            depth += 1
+            i += 1
+            if i < n && pat.byte(i) == '^' { i += 1 }
+            // A leading run of `-`, or a `]` right after the opener, is a member.
+            if i < n && pat.byte(i) == ']' {
+                CaseFacts.see(mut facts, false)
+                i += 1
+            }
+            while i < n && pat.byte(i) == '-' {
+                CaseFacts.see(mut facts, false)
                 i += 1
             }
         } else if c == ']' {
             depth -= 1
             i += 1
-            if depth == 0 { return (found, i) }
+            if depth == 0 { return i }
+        } else if (c == '&' || c == '-' || c == '~') && next == c {
+            i += 2
+        } else if x_mode && case_x_space(c) {
+            i += 1
+        } else if x_mode && c == '#' {
+            i = case_skip_past(pat, i, NL)
         } else {
-            let (up, step) = scalar_is_upper(pat, i)
-            if up { found = true }
-            i += step
+            i = CaseFacts.see_at(mut facts, pat, i)
         }
     }
-    (found, n)
+    n
 }
 
 /// Whether `b` is an inline flag letter or the `-` that separates them.
@@ -154,29 +174,29 @@
     b == 'i' || b == 'm' || b == 's' || b == 'u' || b == 'x' || b == 'U' || b == 'R' || b == '-'
 }
 
-/// Whether `pat` holds an uppercase literal that ripgrep 16.0.0's smart case sees: literals,
-/// `\x`/`\u`/`\U` escapes, `\Q...\E` text and class members count regardless of inline `(?i)` or
-/// `(?i:...)`, while group names, `(?#...)` comments, `(?x)` `#...\n` comments, flag letters,
-/// and property names do not.
-priv fn regex_has_upper_literal(pat: str) -> bool {
+/// Records the literals of `pat` that ripgrep 16.0.0's smart case sees: plain and escaped scalars
+/// and class members count regardless of inline `(?i)` or `(?i:...)`, while metacharacters,
+/// repetition bounds, class names, group names, flag letters and `(?x)` comments do not.
+/// `pat` must be one the regex engine accepts.
+priv fn case_facts(pat: str, mut facts: CaseFacts) {
     let n: u64 = pat.len
     let stack: buf<CaseScope> = std.buf.new<CaseScope>()
     let x_mode: bool = false
     let i: u64 = 0
-    while i < n {
+    while i < n && !facts.upper {
         let c: u8 = pat.byte(i)
         if x_mode && c == '#' {
-            let j: u64 = i + 1
-            while j < n && pat.byte(j) != NL { j += 1 }
-            i = if j < n { j + 1 } else { n }
+            i = case_skip_past(pat, i, NL)
+        } else if x_mode && case_x_space(c) {
+            i += 1
         } else if c == '\\' {
-            let (up, next) = case_escape_upper(pat, i)
-            if up { return true }
-            i = next
+            i = case_escape(pat, i, mut facts)
         } else if c == '[' {
-            let (up, next) = case_class_upper(pat, i)
-            if up { return true }
-            i = next
+            i = case_class(pat, i, x_mode, mut facts)
+        } else if c == '{' {
+            i = case_skip_past(pat, i, '}')
+        } else if c == '.' || c == '^' || c == '$' || c == '|' || c == '*' || c == '+' || c == '?' {
+            i += 1
         } else if c == ')' {
             if stack.len() > 0 {
                 let f: CaseScope = stack.pop()
@@ -185,79 +205,59 @@
             i += 1
         } else if c == '(' && i + 1 < n && pat.byte(i + 1) == '?' {
             let kind: u8 = if i + 2 < n { pat.byte(i + 2) } else { 0u8 }
-            if kind == '#' {
-                let j: u64 = i + 3
-                while j < n && pat.byte(j) != ')' { j += 1 }
-                i = if j < n { j + 1 } else { n }
-            } else if kind == 'P' && i + 3 < n && pat.byte(i + 3) == '<' {
+            if kind == 'P' || kind == '<' {
                 stack.push(CaseScope { x_mode })
-                let j: u64 = i + 4
-                while j < n && pat.byte(j) != '>' { j += 1 }
-                i = if j < n { j + 1 } else { n }
-            } else if kind == '<' && i + 3 < n && pat.byte(i + 3) != '=' && pat.byte(i + 3) != '!' {
-                stack.push(CaseScope { x_mode })
-                let j: u64 = i + 3
-                while j < n && pat.byte(j) != '>' { j += 1 }
-                i = if j < n { j + 1 } else { n }
-            } else if kind == '<' {
-                stack.push(CaseScope { x_mode })
-                i = if i + 4 < n { i + 4 } else { n }
-            } else if case_flag_char(kind) {
+                i = case_skip_past(pat, i, '>')
+            } else {
                 let j: u64 = i + 2
                 let negate: bool = false
                 let next_x: bool = x_mode
-                while j < n {
+                while j < n && case_flag_char(pat.byte(j)) {
                     let f: u8 = pat.byte(j)
-                    if f == '-' { negate = true; j += 1 }
-                    else if f == 'x' { next_x = !negate; j += 1 }
-                    else if case_flag_char(f) { j += 1 }
-                    else { break }
-                }
-                if j < n && pat.byte(j) == ':' {
-                    stack.push(CaseScope { x_mode })
-                    x_mode = next_x
-                    i = j + 1
-                } else {
-                    x_mode = next_x
-                    i = if j < n { j + 1 } else { n }
+                    if f == '-' { negate = true } else if f == 'x' { next_x = !negate }
+                    j += 1
                 }
-            } else {
-                stack.push(CaseScope { x_mode })
-                i = if i + 3 < n { i + 3 } else { n }
+                if j < n && pat.byte(j) == ':' { stack.push(CaseScope { x_mode }) }
+                x_mode = next_x
+                i = if j < n { j + 1 } else { n }
             }
         } else if c == '(' {
             stack.push(CaseScope { x_mode })
             i += 1
         } else {
-            let (up, step) = scalar_is_upper(pat, i)
-            if up { return true }
-            i += step
+            i = CaseFacts.see_at(mut facts, pat, i)
         }
     }
-    false
 }
 
-priv fn has_upper_literal(pat: str, fixed: bool, engine: RegexEngine) -> bool {
-    if !fixed {
-        if engine is RegexEngine.Pcre2 {
-            return has_upper_pcre_literal(pat)
-        }
-        if needs_regex(pat) {
-            if engine is RegexEngine.Auto {
-                return try { regex.analyze_runtime(pat)?.has_upper_literal || regex_has_upper_literal(pat) } catch {
-                    regex.Refused { .. } => if regex.needs_pcre(pat) { has_upper_pcre_literal(pat) } else { true },
-                }
+/// Smart case for a pattern set, as ripgrep decides it. The default engine folds when the set has
+/// a literal and no uppercase one; PCRE2 folds unless a scalar outside `\` escapes is uppercase. A
+/// set the default engine refuses stays case-sensitive, and `--auto-hybrid-regex` hands a set
+/// that needs PCRE2 to PCRE2 whole.
+priv fn smart_case_folds(patterns: [str], fixed: bool, engine: RegexEngine) -> bool {
+    let facts: CaseFacts = CaseFacts {}
+    let pcre: bool = !fixed && engine is RegexEngine.Pcre2
+    if !fixed && !pcre {
+        for p in patterns {
+            if !needs_regex(p) { continue }
+            let refused: bool = try { let _ = regex.analyze_runtime(p)?; false } catch { regex.Refused { .. } => true }
+            if refused {
+                if !(engine is RegexEngine.Auto) || !regex.needs_pcre(p) { return false }
+                pcre = true
             }
-            return try { regex.analyze_runtime(pat)?.has_upper_literal || regex_has_upper_literal(pat) } catch { regex.Refused { .. } => true }
         }
     }
-    let i: u64 = 0
-    while i < pat.len {
-        let (up, step) = scalar_is_upper(pat, i)
-        if up { return true }
-        i += step
+    for p in patterns {
+        if pcre {
+            if has_upper_pcre_literal(p) { return false }
+        } else if !fixed && needs_regex(p) {
+            case_facts(p, mut facts)
+        } else {
+            let i: u64 = 0
+            while i < p.len && !facts.upper { i = CaseFacts.see_at(mut facts, p, i) }
+        }
     }
-    false
+    pcre || (facts.literal && !facts.upper)
 }
 
 /// Resolves the effective case-folding flag once every flag and pattern has been collected.
@@ -265,10 +265,7 @@
     match mode {
         .Sensitive => false,
         .Insensitive => true,
-        .Smart => {
-            for p in patterns { if has_upper_literal(p, fixed, engine) { return false } }
-            true
-        },
+        .Smart => smart_case_folds(patterns, fixed, engine),
     }
 }
 
--- a/apps/bgrep/README.md
+++ b/apps/bgrep/README.md
@@ -167,7 +167,7 @@
 | `--unicode`, `--pcre2-unicode` | Unicode `\w`, `\d`, `\s`, `\b` and case folding (default) |
 | `-i`, `--ignore-case` | Case-insensitive (Unicode simple case folding) |
 | `-s`, `--case-sensitive` | Case-sensitive (default) |
-| `-S`, `--smart-case` | Case-insensitive unless the pattern has an uppercase letter |
+| `-S`, `--smart-case` | Case-insensitive when the pattern has a literal and none of its literals is uppercase (`\p{Lu}` and `[[:upper:]]` are not literals) |
 | `-v`, `--invert-match` | Select lines that don't match |
 | `-w`, `--word-regexp` | Whole words only (Unicode word boundaries) |
 | `-x`, `--line-regexp` | Whole lines only |
```
