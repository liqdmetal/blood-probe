Here is a patch: one `match` record per line, unless a single match crosses the line boundary.

- Random patterns against `rg 16.0.0`, 32,263 cases without `-r`: 0 got worse. In the seed that leaves out unrelated flags, 335 of 11,068 differed before and 21 after. The leftovers I looked at are different matches, not record grouping.
- **With `-r` there is one narrow regression.** `printf 'b\n\n\nB' | bgrep --no-config -U --json -r '<$0$1>' '(?m)^\s*$'` should give the replacement `<\n>`, and with the patch it gives `<\n\n>`. Out of 2,251 cases with `-r`, 352 differed from `rg` before and 32 after, but 9 of those 32 were right before. Plain `-U -r` output already has the same mistake without the patch, so the cause is probably in how matches are replayed for replacements.
- `blood test apps/bgrep` on `dev` 13e6d06a: 448 of 450, with the same 2 failures on unpatched code (I ran as root). The new test fails without the source change.
- Works together with the patches for #2703, #2756 and #2759: built as one, 0 cases got worse.
- Applies cleanly to `dev` 37a6a134. The patch for #2700 edits the same file.

```diff
--- a/apps/bgrep/output/multiline.blood
+++ b/apps/bgrep/output/multiline.blood
@@ -30,30 +30,6 @@
     out
 }
 
-/// Whether any block span intersects the physical line `[rel_lo..rel_hi)`.
-priv fn line_has_span(block_subs: [Submatch], rel_lo: u64, rel_hi: u64) -> bool {
-    for k in 0..block_subs.len {
-        let sm: Submatch = block_subs[k]
-        if sm.end < rel_lo { continue }
-        if sm.start > rel_hi { break }
-        if clip_span(sm, rel_lo, rel_hi, false) is .Some(_) { return true }
-    }
-    false
-}
-
-/// The block spans belonging to the physical line range `[rel_lo..rel_hi)` (terminators included),
-/// re-based to `rel_lo` and clamped to the range so multi-line matches never underflow `u64`.
-priv fn line_spans(block_subs: [Submatch], rel_lo: u64, rel_hi: u64) -> Vec<Submatch> {
-    let out: Vec<Submatch> = Vec.new()
-    for k in 0..block_subs.len {
-        let sm: Submatch = block_subs[k]
-        if sm.end < rel_lo { continue }
-        if sm.start > rel_hi { break }
-        if clip_span(sm, rel_lo, rel_hi, false) is .Some(c) { out.push(c) }
-    }
-    out
-}
-
 priv fn push_group_sep(mut out: std.bytes.Bytes, opts: Options, fmt: Format) {
     push_context_sep(mut out, opts.context_separator, fmt)
 }
@@ -290,41 +266,40 @@
     rv[rv.len() - 1] != fmt.term
 }
 
-/// Emits the `--json` records of one multiline block: a run of adjacent lines holding spans is one
-/// record, while a line kept matched by an empty match right after `\n` (no span of its own) gets
-/// its own record with `submatches: []`, matching `rg -U --json`.
+/// Emits the `--json` records of one multiline block, matching `rg -U --json`: one record per
+/// line, joined with the next line only while a span crosses the boundary. A line kept matched by
+/// an empty match right after `\n` (no span of its own) gets a record with `submatches: []`.
 priv fn emit_multi_json_block(
     mut out: std.bytes.Bytes, path: [u8], data: [u8], blk: MultiBlock, opts: Options, e: Engine,
 ) {
     let chunk: [u8] = data[blk.start..blk.full_end]
     let jpath: std.bytes.Bytes = json_path(path, opts)
-    let all: [Submatch] = blk.subs.view_of()
-    let no_subs: [Submatch] = []
-    let pos: u64 = 0
+    let subs: [Submatch] = blk.subs.view_of()
+    // Replacements read the whole block, so captures and look-around see across record borders.
+    let caps: buf<regex.Captures> = match opts.replace {
+        Option.Some(tpl) => if subs.len > 0 { line_captures_for(chunk, tpl, e) } else { std.buf.new<regex.Captures>() },
+        Option.None => std.buf.new<regex.Captures>(),
+    }
+    let pcre_cur: PcreReplayCursor = PcreReplayCursor {}
     let ln: u64 = blk.first_line
-    while pos < chunk.len {
-        let nl: u64 = std.bytes.find_byte(chunk, pos, chunk.len, NL)
-        let full_end: u64 = if nl < chunk.len { nl + 1 } else { chunk.len }
-        if !line_has_span(all, pos, full_end) {
-            json_line_record(mut out, jpath.view_of(), opts.line_number, ln, blk.start + pos, chunk[pos..full_end], no_subs, LineKind.Match, opts.replace, e)
-            ln += 1
-            pos = full_end
-        } else {
-            let g_end: u64 = full_end
-            let scan: u64 = full_end
-            while scan < chunk.len {
-                let n2: u64 = std.bytes.find_byte(chunk, scan, chunk.len, NL)
-                let f2: u64 = if n2 < chunk.len { n2 + 1 } else { chunk.len }
-                if !line_has_span(all, scan, f2) { break }
-                g_end = f2
-                scan = f2
-            }
-            let gsubs: Vec<Submatch> = line_spans(all, pos, g_end)
-            json_line_record_multi(mut out, jpath.view_of(), opts.line_number, ln, blk.start + pos, chunk[pos..g_end], gsubs.view_of(), LineKind.Match, opts.replace, e)
-            ln += count_lines(chunk[pos..g_end])
-            pos = g_end
+    let start: u64 = 0
+    let first: u64 = 0
+    while start < chunk.len {
+        let end: u64 = start
+        let next: u64 = first
+        let lines: u64 = 0
+        loop {
+            let nl: u64 = std.bytes.find_byte(chunk, end, chunk.len, NL)
+            end = if nl < chunk.len { nl + 1 } else { chunk.len }
+            lines += 1
+            while next < subs.len && subs[next].start < end { next += 1 }
+            if end == chunk.len || next == first || subs[next - 1].end <= end { break }
         }
-        if full_end == nl && nl == chunk.len { break }
+        json_record_open(mut out, jpath.view_of(), opts.line_number, ln, blk.start + start, chunk[start..end], LineKind.Match)
+        json_submatches(mut out, chunk, chunk, start, subs, first, next, caps, opts.replace, e, mut pcre_cur)
+        ln += lines
+        start = end
+        first = next
     }
 }
 
--- a/apps/bgrep/output/render.blood
+++ b/apps/bgrep/output/render.blood
@@ -8,7 +8,8 @@
     std.bytes.Bytes.push_str(mut out, "}}\n")
 }
 
-priv fn json_line_record_impl(mut out: std.bytes.Bytes, path: [u8], show_line: bool, number: u64, offset: u64, text: [u8], subs: [Submatch], kind: LineKind, replace: Option<str>, e: Engine, whole_text: bool) {
+/// Appends a `match` or `context` JSON record up to and including the opening `"submatches":[`.
+priv fn json_record_open(mut out: std.bytes.Bytes, path: [u8], show_line: bool, number: u64, offset: u64, text: [u8], kind: LineKind) {
     std.bytes.Bytes.push_str(mut out, "{\"type\":")
     let tag: str = if kind is LineKind.Match { "\"match\"" } else { "\"context\"" }
     std.bytes.Bytes.push_str(mut out, tag)
@@ -21,16 +22,19 @@
     std.bytes.Bytes.push_str(mut out, ",\"absolute_offset\":")
     push_num(mut out, offset)
     std.bytes.Bytes.push_str(mut out, ",\"submatches\":[")
-    let body: [u8] = if whole_text { text } else { text[0..line_body_len(text)] }
-    let caps: buf<regex.Captures> = match replace {
-        Option.Some(tpl) => if subs.len > 0 { line_captures_for(body, tpl, e) } else { std.buf.new<regex.Captures>() },
-        Option.None => std.buf.new<regex.Captures>(),
-    }
+}
+
+/// Appends `subs[first..last]` (offsets into `text`) relative to the record starting at `base`, and
+/// closes the record [[json_record_open]] opened. Replacements expand over `body`, a prefix of `text`
+/// whose matches `caps` holds.
+priv fn json_submatches(
+    mut out: std.bytes.Bytes, text: [u8], body: [u8], base: u64, subs: [Submatch], first: u64, last: u64,
+    caps: buf<regex.Captures>, replace: Option<str>, e: Engine, mut pcre_cur: PcreReplayCursor,
+) {
     let rep: std.bytes.Bytes = std.bytes.Bytes.new()
-    let pcre_cur: PcreReplayCursor = PcreReplayCursor {}
-    for k in 0..subs.len {
+    for k in first..last {
         let sm: Submatch = subs[k]
-        if k > 0 { std.bytes.Bytes.push_byte(mut out, ',') }
+        if k > first { std.bytes.Bytes.push_byte(mut out, ',') }
         std.bytes.Bytes.push_str(mut out, "{\"match\":")
         json_data(mut out, text[sm.start..sm.end])
         if replace is Option.Some(tpl) {
@@ -40,9 +44,9 @@
             json_data(mut out, rep.view_of())
         }
         std.bytes.Bytes.push_str(mut out, ",\"start\":")
-        push_num(mut out, sm.start)
+        push_num(mut out, sm.start - base)
         std.bytes.Bytes.push_str(mut out, ",\"end\":")
-        push_num(mut out, sm.end)
+        push_num(mut out, sm.end - base)
         std.bytes.Bytes.push_byte(mut out, 125u8)
     }
     std.bytes.Bytes.push_str(mut out, "]}}\n")
@@ -50,13 +54,14 @@
 
 /// Appends one `match` or `context` JSON record for a buffered line (body without its terminator).
 pub fn json_line_record(mut out: std.bytes.Bytes, path: [u8], show_line: bool, number: u64, offset: u64, text: [u8], subs: [Submatch], kind: LineKind, replace: Option<str>, e: Engine) {
-    json_line_record_impl(mut out, path, show_line, number, offset, text, subs, kind, replace, e, false)
-}
-
-/// Appends one `match` or `context` JSON record for a multiline `-U` block, expanding `-r`
-/// templates against the full block text so matches consuming `\n` keep `$0` in bounds.
-pub fn json_line_record_multi(mut out: std.bytes.Bytes, path: [u8], show_line: bool, number: u64, offset: u64, text: [u8], subs: [Submatch], kind: LineKind, replace: Option<str>, e: Engine) {
-    json_line_record_impl(mut out, path, show_line, number, offset, text, subs, kind, replace, e, true)
+    json_record_open(mut out, path, show_line, number, offset, text, kind)
+    let body: [u8] = text[0..line_body_len(text)]
+    let caps: buf<regex.Captures> = match replace {
+        Option.Some(tpl) => if subs.len > 0 { line_captures_for(body, tpl, e) } else { std.buf.new<regex.Captures>() },
+        Option.None => std.buf.new<regex.Captures>(),
+    }
+    let pcre_cur: PcreReplayCursor = PcreReplayCursor {}
+    json_submatches(mut out, text, body, 0, subs, 0, subs.len, caps, replace, e, mut pcre_cur)
 }
 
 /// Formats a monotonic nanosecond duration in ripgrep's JSON `Duration` shape.
--- a/apps/bgrep/output_tests.blood
+++ b/apps/bgrep/output_tests.blood
@@ -1566,6 +1566,54 @@
     assert o_fix == "alpha\nbeta\n"
 }
 
+/// Every `match` record of a `--json` run over `f.txt`, without the part they all share.
+priv fn json_match_records(args: [str], input: str) -> Vec<str> fails { Fault, regex.Refused, std.os.Errno, NotFound } {
+    let shared: str = r#"{"type":"match","data":{"path":{"text":"f.txt"},"lines":{"text":"#
+    let (_, out) = cli_run_slice(args, input, "f.txt", true)?
+    let recs: Vec<str> = Vec.new()
+    for line in out.split("\n") {
+        if std.text.starts_with(line, shared) { recs.push(line[shared.len..line.len].clone()) }
+    }
+    recs
+}
+
+test "-U --json gives each line its own record unless one match crosses the boundary" {
+    let e0: str = r#"{"match":{"text":""},"start":0,"end":0}"#
+    let e1: str = r#"{"match":{"text":""},"start":1,"end":1}"#
+    let e2: str = r#"{"match":{"text":""},"start":2,"end":2}"#
+    let nl2: str = r#"{"match":{"text":"\n"},"start":2,"end":3}"#
+    let line_1: str = r#""ab\n"},"line_number":1,"absolute_offset":0,"submatches":["#
+    let line_2: str = r#""cd\n"},"line_number":2,"absolute_offset":3,"submatches":["#
+    for pat in [r"\W*", r"\s*"] {
+        let recs: Vec<str> = json_match_records(["-U", "--json", pat.clone()], "ab\ncd\n")?
+        assert recs == ["$line_1$e0,$e1,$nl2]}}", "$line_2$e1,$nl2]}}"]
+    }
+    let words: Vec<str> = json_match_records(["-U", "--json", r"\w+\n|x*"], "ab\ncd\n")?
+    let ab: str = r#"{"match":{"text":"ab\n"},"start":0,"end":3}"#
+    let cd: str = r#"{"match":{"text":"cd\n"},"start":0,"end":3}"#
+    assert words == ["$line_1$ab]}}", "$line_2$cd]}}"]
+    let tail: Vec<str> = json_match_records(["-U", "--json", r"b\n|"], "ab\ncd\n")?
+    let b_nl: str = r#"{"match":{"text":"b\n"},"start":1,"end":3}"#
+    assert tail == ["$line_1$e0,$b_nl]}}", "$line_2$e1,$e2]}}"]
+
+    // Lines 1-2 share a record because `b\nc` crosses; line 3 does not join them.
+    let joined: Vec<str> = json_match_records(["-U", "--json", r"b\nc|d\n|"], "ab\ncd\nef\n")?
+    let pair: str = r#""ab\ncd\n"},"line_number":1,"absolute_offset":0,"submatches":["#
+    let cross: str = r#"{"match":{"text":"b\nc"},"start":1,"end":4},{"match":{"text":"d\n"},"start":4,"end":6}"#
+    let line_3: str = r#""ef\n"},"line_number":3,"absolute_offset":6,"submatches":["#
+    assert joined == ["$pair$e0,$cross]}}", "$line_3$e1,$e2]}}"]
+
+    // Captures and look-behind still see the whole block, not just the record's own line.
+    for (engine, pat) in [("--engine=default", r"(b)\n|c(d)|"), ("-P", r"(b)\n|(?<=\nc)(d)|")] {
+        let reps: Vec<str> = json_match_records([engine.clone(), "-U", "--json", "-r", "<$$1$$2>", pat.clone()], "ab\ncd\n")?
+        assert reps.len() == 2 && reps[0].contains(r#""replacement":{"text":"<b>"}"#)
+        assert reps[1].contains(r#""replacement":{"text":"<d>"}"#)
+    }
+    // The record split leaves the statistics alone.
+    let (_, stats) = cli_run_slice(["-U", "--json", r"\W*"], "ab\ncd\n", "f.txt", true)?
+    assert stats.contains(r#""matched_lines":2,"matches":5"#)
+}
+
 test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
     let input: str = "head\nfoo\nbar\ntail\n"
     let pat: str = "foo\\nbar"
```
