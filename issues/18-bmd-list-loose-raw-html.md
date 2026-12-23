## Summary

`bmd` renders a list as tight when a blank line separates items and one of those items is only
an **unterminated HTML block opener** (`<style>`, `<pre>`, `<script>`, `<?`, `<![CDATA[`, …).
CommonMark / cmark treats the list as loose. Per CommonMark 0.31.2 §5.3 ("A list is loose if
any of its constituent list items are separated by blank lines, or if any … directly contain
two block-level elements with a blank line between them"), the list should be loose.

## Environment

- `bmd 0.1.0` (`pkg/md`), built from `dev` HEAD `12cb7cf5d3` (Linux x86_64, Blood 0.0.19)
- references: `cmark 0.31.2` built from tag; `cmark-gfm 0.29.0.gfm.13`
- `bmd --commonmark --html --unsafe-html` matches `cmark 0.31.2` byte-for-byte on all 652
  CommonMark 0.31.2 `spec.json` examples, so this corner is not covered by a spec example.

## Reproduction

```sh
printf '1. <style>\n\n1. bar\n' | bmd --commonmark --html --unsafe-html
```
```text
<ol>
<li>
<style>

</li>
<li>bar</li>
</ol>
```

`cmark 0.31.2 --unsafe` (and `cmark-gfm --unsafe`, and GFM mode):

```text
<ol>
<li>
<style>

</li>
<li>
<p>bar</p>
</li>
</ol>
```

More affected inputs (all `DIFF` against cmark 0.31.2 unless noted):

| markdown | note |
|---|---|
| `1. <pre>\n\n1. bar\n` | same |
| `1. <script>\n\n1. bar\n` | same |
| `- <style>\n\n- bar\n` | bullet list |
| `1. a\n2. <style>\n\n3. bar\n` | cmark makes the whole list loose (`<p>a</p>` etc.); bmd keeps `<li>a</li>` |
| `1. <style>\n\n   bar\n\n2. baz\n` | same |
| `1. <?php\n\n1. bar\n`, `1. <![CDATA[\n\n1. bar\n`, `1. <style\n\n1. bar\n` | same |

Agreeing controls: `1. <style>x</style>\n\n1. bar` (closed on the same line),
`1. <!-- c -->\n\n1. bar` (type 2 comment), `1. <div>\n\n1. bar` (type 6 ends at the blank
line), `1. <style>\nfoo\n\n1. bar` (cmark also ends the list at `foo`), and any 3-item list
whose loose pair is elsewhere (`1. <style>\n\n1. bar\n\n1. baz\n` — both loose).

## Cause

`pkg/md/scan.blood`, `literal_line`, the `.Raw { kind }` branch:

```blood
        .Raw { kind } => {
            if blank && kind is .UntilBlank { return false }
            append_line(mut p, s, pos)
            …
```

For non-`.UntilBlank` raw kinds (HTML block types 1–5) a blank line is appended to the raw
block, but `p.separated` stays false — unlike the `.Indented` branch a few lines below, which
does `p.separated = true` on a blank line. When the next peer item starts, `begin_item` checks
`if p.separated { loosen(mut p, list) }` and never fires, so the list stays `.Tight`.

## Patch (verified)

```diff
--- a/pkg/md/scan.blood
+++ b/pkg/md/scan.blood
@@
         .Raw { kind } => {
             if blank && kind is .UntilBlank { return false }
             append_line(mut p, s, pos)
+            if blank { p.separated = true }
```

Verified on `dev 12cb7cf5d3` (Blood 0.0.19, Linux, `BLOOD_JOBS=8`):

- `blood check pkg/md` ok
- `blood test pkg/md` → picked=141 passed=141 failed=0
- `blood test apps/bmd` → picked=20 passed=20 failed=0
- CommonMark 0.31.2 spec: 652/652 identical to `cmark 0.31.2` (was 652/652)
- 17-case looseness battery above: 0 diffs vs `cmark 0.31.2` (was 9 diffs / 8 same)
- 2,400 random GFM documents (3 seeds × 800) vs `cmark-gfm`: no unclassified diff (only the known
  checkbox attribute order, entities, www/escaped autolinks)

A regression test could be `assert to_html_with("1. <style>\n\n1. bar\n", …) == "<ol>\n<li>\n<style>\n\n</li>\n<li>\n<p>bar</p>\n</li>\n</ol>\n"` and the bullet-list variant.
