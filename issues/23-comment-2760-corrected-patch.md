**Please don't use the patch in the issue body: it causes a regression.** A corrected version is below.

`if blank { p.separated = true }` sets the flag but never clears it when a non-blank line follows inside the same raw block. A blank line in the *middle* of an HTML block then makes the list loose:

```sh
printf '1. <!-- c\n\n   -->\n1. x\n' | bmd --commonmark --html --unsafe-html
```

`cmark 0.31.2` and the unpatched `bmd` both print `<li>x</li>` (tight). With the patch from the issue body it becomes `<li>\n<p>x</p>\n</li>`.

The blank line separates the items only if it is the last line of the block, so the flag has to follow each line: `p.separated = blank`.

Compared with `cmark 0.31.2 --unsafe` on random list documents, built from `dev` ec1f99f8 (`pkg/md` is unchanged at 13e6d06a):

| version | documents | differ from cmark | newly broken |
|---|---|---|---|
| unpatched | 37,556 | 1,107 | |
| patch in the issue body | 37,556 | 221 | 142 |
| corrected, seed 1 | 37,584 | 79 (was 1,108) | 0 |
| corrected, seed 2 | 37,739 | 77 (was 1,139) | 0 |

The remaining differences I looked at are a separate case: an empty item followed by two blank lines with trailing spaces.

`blood test pkg/md`: 142 of 142, including the new test, which fails without the source change. `blood test apps/bmd`: 20 of 20. Both also pass on `dev` 13e6d06a with `blood 0.0.21`.

```diff
--- a/pkg/md/block_tests.blood
+++ b/pkg/md/block_tests.blood
@@ -287,3 +287,16 @@
     split_row_spans_ex(row_tick, 0u64, row_tick.len, true, mut spans)
     assert spans.len() == 3u64
 }
+
+test "a blank line inside an unterminated HTML block still separates list items" {
+    for opener in ["<style>", "<pre>", "<script>", "<?php", "<![CDATA["] {
+        let want: str = "<li>\n$opener\n\n</li>\n<li>\n<p>bar</p>\n</li>\n"
+        assert common("1. $opener\n\n1. bar\n") == "<ol>\n$want</ol>\n"
+        assert common("- $opener\n\n- bar\n") == "<ul>\n$want</ul>\n"
+    }
+    // Every item of the list turns loose; a blank line inside the block, not at its end, separates nothing.
+    assert common("1. a\n2. <style>\n\n3. bar\n") == "<ol>\n<li>\n<p>a</p>\n</li>\n<li>\n<style>\n\n</li>\n<li>\n<p>bar</p>\n</li>\n</ol>\n"
+    assert common("1. <style>\n\n   x\n1. bar\n") == "<ol>\n<li>\n<style>\n\nx\n</li>\n<li>bar</li>\n</ol>\n"
+    assert common("- <?php\n\n  ?>\n- bar\n") == "<ul>\n<li>\n<?php\n\n?>\n</li>\n<li>bar</li>\n</ul>\n"
+    assert common("1. <style>\n1. bar\n") == "<ol>\n<li>\n<style>\n</li>\n<li>bar</li>\n</ol>\n"
+}
--- a/pkg/md/scan.blood
+++ b/pkg/md/scan.blood
@@ -708,6 +708,7 @@
         .Raw { kind } => {
             if blank && kind is .UntilBlank { return false }
             append_line(mut p, s, pos)
+            p.separated = blank
             if p.track_offsets {
                 p.leaf_src_end = p.line_end
                 p.last_content_end = p.line_end
```
