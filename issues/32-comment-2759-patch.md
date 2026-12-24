Here is a patch. It adds ripgrep's check that a match ends after the start of the line, so an empty match at the first byte prints no row.

It applies only when `-r` is not given, and leaves the `--replace` case to #2700. That should also settle the question above: the filter looks at the original match, never at the replacement's length.

- Random patterns against `rg 16.0.0`, 34,721 cases: 0 got worse. In the seed that leaves out unrelated flags, 1,740 of 11,467 differed before and 20 after.
- `blood test apps/bgrep` on `dev` 13e6d06a: 448 of 450, with the same 2 failures on unpatched code (I ran as root). The new test fails without the source change.
- Works together with the patch for #2703. The patch for #2700 needs a small hand merge in the same function.
- Applies cleanly to `dev` 37a6a134.

```diff
--- a/apps/bgrep/output/multiline.blood
+++ b/apps/bgrep/output/multiline.blood
@@ -183,7 +183,9 @@
     }
 }
 
-/// Emits `--vimgrep` output for a multiline block: one `path:line:col:first_line_text` row per submatch.
+/// Emits `--vimgrep` output for a multiline block: one `path:line:col:first_line_text` row per
+/// submatch. An empty match at the first byte of a line covers no part of it and gets no row,
+/// matching `rg -U --vimgrep`; the match still counts.
 priv fn emit_multi_vimgrep_block(
     mut out: std.bytes.Bytes, path: [u8], data: [u8], blk: MultiBlock,
     opts: Options, fmt: Format, e: Engine, allow_whole_fallback: bool,
@@ -208,6 +210,7 @@
         prev_off = sm.start
         let ln: u64 = cur_ln
         let ls: u64 = line_begin(chunk, sm.start)
+        if (opts.replace is Option.None) && sm.end == ls { continue }
         let nl: u64 = std.bytes.find_byte(chunk, ls, chunk.len, NL)
         let full_le: u64 = if nl < chunk.len { nl + 1 } else { chunk.len }
         let line_slice: [u8] = chunk[ls..full_le]
--- a/apps/bgrep/output_tests.blood
+++ b/apps/bgrep/output_tests.blood
@@ -1566,6 +1566,26 @@
     assert o_fix == "alpha\nbeta\n"
 }
 
+test "-U --vimgrep prints no row for an empty match at the first byte of a line" {
+    let rows: [(str, str)] = [
+        (r"\W*", "f.txt:1:2:ab\nf.txt:1:3:ab\nf.txt:2:2:cd\nf.txt:2:3:cd\n"),
+        (r"\s*", "f.txt:1:2:ab\nf.txt:1:3:ab\nf.txt:2:2:cd\nf.txt:2:3:cd\n"),
+        (r"b\n|", "f.txt:1:2:ab\nf.txt:2:2:cd\nf.txt:2:3:cd\n"),
+        ("$", "f.txt:1:3:ab\nf.txt:2:3:cd\n"),
+        ("^", ""),
+    ]
+    for (pat, want) in rows {
+        let (hit, out) = cli_run_slice(["-U", "--vimgrep", pat.clone()], "ab\ncd\n", "f.txt", true)?
+        assert hit.matched && out == want
+    }
+    // A pattern that cannot match `\n` is searched line by line, where the row stays.
+    let (_, by_line) = cli_run_slice(["-U", "--vimgrep", "x*"], "ab\n", "f.txt", true)?
+    assert by_line == "f.txt:1:1:ab\nf.txt:1:2:ab\nf.txt:1:3:ab\n"
+    // A non-empty match at column 1 and the terminator of an empty line keep theirs.
+    let (_, kept) = cli_run_slice(["-U", "--vimgrep", r"a|\n"], "ab\n\n", "f.txt", true)?
+    assert kept == "f.txt:1:1:ab\nf.txt:1:3:ab\nf.txt:2:1:\n"
+}
+
 test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
     let input: str = "head\nfoo\nbar\ntail\n"
     let pat: str = "foo\\nbar"
```
