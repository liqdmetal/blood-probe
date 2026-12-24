Here is a patch for the backslash-escape part. It does not cover URLs after `<` or `www.` with a single label, so it doesn't close this issue.

`a\_b@c.de` now links `a_b@c.de`, and `foo\+@bar.example.com` is linked, as in `cmark-gfm`.

**It conflicts with the patch in #3154.** One hunk in `auto_email_at` fails, and after merging it by hand `a\_b@c.de` gets the wrong `href` (`mailto:a%5C_b@c.de`). #3154 sets addresses with `_` aside and links their raw source later, so whichever lands second has to resolve the escapes there. I haven't written that merge.

- Random text with escaped addresses against `cmark-gfm`, 6,000 cases: 2,237 differed before, 641 after. 3 got worse, for example `\.\_@b.\_de@@c.de x`. They have two `@`, two addresses run together, or `.-` right after the domain, and without the backslashes the same text already differs from `cmark-gfm` today.
- `blood test pkg/md` on `dev` 13e6d06a: 142 of 142, and `apps/bmd` 20 of 20. The new test fails without the source change.
- Applies cleanly to `dev` 37a6a134.

```diff
--- a/pkg/md/autolink.blood
+++ b/pkg/md/autolink.blood
@@ -203,22 +203,45 @@
     true
 }
 
+/// The start of the character at `at`, or of the backslash escaping it. The run of backslashes
+/// is counted back to `from`, where the lexer stands between two characters.
+@inline @overflow(wrap)
+priv fn auto_char_start(s: [u8], from: u64, at: u64) -> u64 {
+    if at == from || s[at - 1] != '\\' || !inl_punct(s[at]) { return at }
+    let run = at - 1
+    while run > from && s[run - 1] == '\\' { run -= 1 }
+    if (at - run) % 2 == 1 { at - 1 } else { at }
+}
+
+/// The character at `i` with its backslash escape resolved, and the index past it. Past the end it
+/// reads as a space, which no part of an address accepts.
+@inline @overflow(wrap)
+priv fn auto_char(s: [u8], i: u64) -> (u8, u64) {
+    if i >= s.len { return (' ', i) }
+    if s[i] == '\\' && i + 1 < s.len && inl_punct(s[i + 1]) { return (s[i + 1], i + 2) }
+    (s[i], i + 1)
+}
+
+/// An address is recognized in text whose escapes are already resolved, so `a\_b@c.de` is one
+/// address. The returned span is in source bytes, backslashes included.
 @overflow(wrap)
 priv fn auto_email_at(s: [u8], mail: u64, from: u64) -> AutoHit {
-    let st = mail
-    while st > from && auto_local_byte(s[st - 1]) { st -= 1 }
-    if st == mail { return AUTO_NONE }
+    let at = auto_char_start(s, from, mail)
+    let st = at
+    while st > from && auto_local_byte(s[st - 1]) { st = auto_char_start(s, from, st - 1) }
+    if st == at { return AUTO_NONE }
     let i = mail + 1
     let segment = i
     let dot = false
     while i < s.len {
-        let b = s[i]
+        let (b, next) = auto_char(s, i)
         if b == '.' {
-            if i == segment || i + 1 >= s.len || !email_domain_byte(s[i + 1]) { break }
+            let (after, _) = auto_char(s, next)
+            if i == segment || !email_domain_byte(after) { break }
             dot = true
-            segment = i + 1
+            segment = next
         } else if !email_domain_byte(b) { break }
-        i += 1
+        i = next
     }
     if !dot || i == segment || !std.text.is_ascii_alnum(s[i - 1]) { return AUTO_NONE }
     if address_prefix(s, from, st, b"mailto:") {
@@ -230,9 +253,9 @@
             // GFM §6.9: a single resource segment, which can itself look like an address.
             // A dot needs a following alphanumeric byte, so trailing punctuation stays out.
             while i < s.len {
-                let b = s[i]
-                if std.text.is_ascii_alnum(b) || b == '@' { i += 1 }
-                else if b == '.' && i + 1 < s.len && std.text.is_ascii_alnum(s[i + 1]) { i += 1 }
+                let (b, next) = auto_char(s, i)
+                let (after, _) = auto_char(s, next)
+                if std.text.is_ascii_alnum(b) || b == '@' || (b == '.' && std.text.is_ascii_alnum(after)) { i = next }
                 else { break }
             }
         }
@@ -333,7 +356,7 @@
     let b: u8 = s[probe]
     if b == 'w' {
         let st: u64 = probe
-        while st > from && auto_local_byte(s[st - 1u64]) { st -= 1u64 }
+        while st > from && (auto_local_byte(s[st - 1u64]) || s[st - 1u64] == '\\') { st -= 1u64 }
         if st > from && s[st - 1u64] == ':' { st = if st - from >= 7u64 { st - 7u64 } else { from } }
         st
     }
--- a/pkg/md/gfm_tests.blood
+++ b/pkg/md/gfm_tests.blood
@@ -33,6 +33,38 @@
     assert github("www.example.org/a&AMP;") == "<p><a href=\"http://www.example.org/a\">www.example.org/a</a>&amp;</p>\n"
 }
 
+/// One paragraph holding `pre`, a mailto link to `addr`, and `post`.
+priv fn mail_line(pre: str, addr: str, post: str) -> str {
+    "<p>$pre<a href=\"mailto:$addr\">$addr</a>$post</p>\n"
+}
+
+test "GFM addresses are matched after backslash escapes are resolved, as cmark-gfm does" {
+    assert github(r"a\_b@c.de") == mail_line("", "a_b@c.de", "")
+    assert github(r"foo\+@bar.example.com") == mail_line("", "foo+@bar.example.com", "")
+    assert github(r"see \_a\.b\-c@d.ef.") == mail_line("see ", "_a.b-c@d.ef", ".")
+    assert github(r"a_b\_c_d@e.fg") == mail_line("", "a_b_c_d@e.fg", "")
+    assert github(r"a\@b\-c\.de x") == mail_line("", "a@b-c.de", " x")
+    assert github(r"*a\_b@c.de*") == "<p><em><a href=\"mailto:a_b@c.de\">a_b@c.de</a></em></p>\n"
+    // The `ww` probe must also step back over an escape, with and without an earlier code span.
+    assert github(r"x a\_ww@b.de y") == mail_line("x ", "a_ww@b.de", " y")
+    assert github(r"`x` a\_ww@b.de") == mail_line("<code>x</code> ", "a_ww@b.de", "")
+    // An escaped backslash is a literal one, and an escaped byte outside the address ends it.
+    assert github(r"a\\_b@c.de") == mail_line(r"a\", "_b@c.de", "")
+    assert github(r"a\\\_b@c.de") == mail_line(r"a\", "_b@c.de", "")
+    assert github(r"a\*b@c.de\!") == mail_line("a*", "b@c.de", "!")
+    assert github(r"a@b.de\_") == "<p>a@b.de_</p>\n"
+    // Explicit schemes keep their label; a URL keeps its backslashes.
+    assert github(r"mailto:a\_b@c.de") == "<p><a href=\"mailto:a_b@c.de\">mailto:a_b@c.de</a></p>\n"
+    assert github(r"xmpp:a\_b@c.de/x\.y") == "<p><a href=\"xmpp:a_b@c.de/x.y\">xmpp:a_b@c.de/x.y</a></p>\n"
+    assert github(r"https://a.b/x\_y") == "<p><a href=\"https://a.b/x%5C_y\">https://a.b/x\\_y</a></p>\n"
+    // Inside a link label the escape is ordinary text, and CommonMark has no bare addresses.
+    assert github(r"[a\_b@c.de](x)") == "<p><a href=\"x\">a_b@c.de</a></p>\n"
+    assert common(r"a\_b@c.de") == "<p>a_b@c.de</p>\n"
+    let cells = github("| a\\_b@c.de |\n|---|\n| x\\_ww@c.de |\n")
+    assert cells.contains("<th><a href=\"mailto:a_b@c.de\">a_b@c.de</a></th>")
+    assert cells.contains("<td><a href=\"mailto:x_ww@c.de\">x_ww@c.de</a></td>")
+}
+
 test "GFM links trim punctuation, not balanced parentheses, and skip markup" {
     assert github("(www.example.org/a(b)).") == "<p>(<a href=\"http://www.example.org/a(b)\">www.example.org/a(b)</a>).</p>\n"
     assert github("www.example.org/a&name;") == "<p><a href=\"http://www.example.org/a\">www.example.org/a</a>&amp;name;</p>\n"
--- a/pkg/md/inline/emit.blood
+++ b/pkg/md/inline/emit.blood
@@ -39,6 +39,7 @@
         .Open { .. } | .Close { .. } => (),
         .AutoUri { st, en } | .AutoEmail { st, en } | .AutoAddr { st, en } | .AutoWww { st, en } => emit_plain_bytes(mut o, sb[st..en], mode),
         .Break { .. } => out_byte(mut o, if mode is .Xhtml { ' ' } else { '\n' }),
+        .PoolEmail { st, en } | .PoolAddr { st, en } => emit_plain_bytes(mut o, out_view_range(sc.pool, st, en), mode),
         .Delim { slot } => out_repeat(mut o, sc.delims[slot].ch, sc.delims[slot].literal),
     }
 }
--- a/pkg/md/inline.blood
+++ b/pkg/md/inline.blood
@@ -62,6 +62,9 @@
     AutoEmail { st: u64, en: u64 }
     AutoAddr { st: u64, en: u64 }
     AutoWww { st: u64, en: u64 }
+    /// A bare address with its backslash escapes resolved into the pool.
+    PoolEmail { st: u64, en: u64 }
+    PoolAddr { st: u64, en: u64 }
     Open { slot: u64 }
     Close { slot: u64 }
     Break { kind: BreakKind }
@@ -79,6 +82,22 @@
     }
 }
 
+/// The token of a bare link. Only an address resolves backslash escapes; a URL keeps them.
+@overflow(wrap)
+priv fn tok_bare(sb: [u8], span: AutoHit, mut pool: Out) -> Tok {
+    let en = auto_end(span)
+    let kind = auto_kind(span)
+    if kind is .Uri | .Www || std.bytes.find_byte(sb, span.st, en, '\\') == en { return tok_autolink(span) }
+    let st = out_len(pool)
+    let i = span.st
+    while i < en {
+        let (b, next) = auto_char(sb, i)
+        out_byte(mut pool, b)
+        i = next
+    }
+    if kind is .Email { .PoolEmail { st, en: out_len(pool) } } else { .PoolAddr { st, en: out_len(pool) } }
+}
+
 /// Intrusive linked-list node for opening/closing tags collected on a delimiter run.
 @derive(Copy)
 priv struct TagNode {
@@ -269,7 +288,7 @@
             }
             let span = bare_finish(sb, bare)
             tr_flush(mut tr, mut sc.toks)
-            sc.toks.push(tok_autolink(span))
+            sc.toks.push(tok_bare(sb, span, mut sc.pool))
             i = auto_end(span)
             continue
         }
@@ -412,6 +431,11 @@
                 let url = text[st..en]
                 emit(.Autolink { kind: .Address, text: url, safe: safe_url_bytes(url) })
             }
+            .PoolEmail { st, en } => emit(.Autolink { kind: .Email, text: out_view_range(inl.pool, st, en), safe: true }),
+            .PoolAddr { st, en } => {
+                let url = out_view_range(inl.pool, st, en)
+                emit(.Autolink { kind: .Address, text: url, safe: safe_url_bytes(url) })
+            }
             .AutoWww { st, en } => emit(.Autolink { kind: .Www, text: text[st..en], safe: true }),
             .Open { slot } => {
                 let link = links[slot]
--- a/pkg/md/render_ansi.blood
+++ b/pkg/md/render_ansi.blood
@@ -560,6 +560,12 @@
                 ans_push_clean(mut o, sb[st..en])
                 ans_leave(mut o, mut attrs.underline, b"\x1b[24m")
             }
+            .PoolEmail { st, en } | .PoolAddr { st, en } => {
+                stage_flush(mut o, buf, mut bp)
+                ans_enter(mut o, mut attrs.underline, b"\x1b[4m")
+                ans_push_clean(mut o, out_view_range(sc.pool, st, en))
+                ans_leave(mut o, mut attrs.underline, b"\x1b[24m")
+            }
             .Open { slot } => {
                 let link = sc.links[slot]
                 if link.kind is .Image {
--- a/pkg/md/render_html.blood
+++ b/pkg/md/render_html.blood
@@ -526,6 +526,8 @@
             .AutoUri { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, s, .Uri, st, en, opts, anchor) }
             .AutoEmail { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, s, .Email, st, en, opts, anchor) }
             .AutoAddr { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, s, .Address, st, en, opts, anchor) }
+            .PoolEmail { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, out_view_range(sc.pool, st, en), .Email, 0, en - st, opts, anchor) }
+            .PoolAddr { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, out_view_range(sc.pool, st, en), .Address, 0, en - st, opts, anchor) }
             .AutoWww { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, s, .Www, st, en, opts, anchor) }
             .Open { slot } => {
                 let link = links[slot]; let allowed = trust_urls(opts) || link.target.safe
```
