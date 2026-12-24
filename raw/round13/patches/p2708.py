import sys
R=sys.argv[1]
def sub(path, pairs):
    s=open(R+path,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1,(path,a[:70],s.count(a))
        s=s.replace(a,b)
    open(R+path,'w',encoding='utf-8').write(s)
sub('/pkg/md/autolink.blood',[
('''@overflow(wrap)
priv fn auto_email_at(s: [u8], mail: u64, from: u64) -> AutoHit {
    let st = mail
    while st > from && auto_local_byte(s[st - 1]) { st -= 1 }
    if st == mail { return AUTO_NONE }
    let i = mail + 1
    let segment = i
    let dot = false
    while i < s.len {
        let b = s[i]
        if b == '.' {
            if i == segment || i + 1 >= s.len || !email_domain_byte(s[i + 1]) { break }
            dot = true
            segment = i + 1
        } else if !email_domain_byte(b) { break }
        i += 1
    }
''','''/// The start of the character at `at`, or of the backslash escaping it. The run of backslashes
/// is counted back to `from`, where the lexer stands between two characters.
@inline @overflow(wrap)
priv fn auto_char_start(s: [u8], from: u64, at: u64) -> u64 {
    if at == from || s[at - 1] != '\\\\' || !inl_punct(s[at]) { return at }
    let run = at - 1
    while run > from && s[run - 1] == '\\\\' { run -= 1 }
    if (at - run) % 2 == 1 { at - 1 } else { at }
}

/// The character at `i` with its backslash escape resolved, and the index past it. Past the end it
/// reads as a space, which no part of an address accepts.
@inline @overflow(wrap)
priv fn auto_char(s: [u8], i: u64) -> (u8, u64) {
    if i >= s.len { return (' ', i) }
    if s[i] == '\\\\' && i + 1 < s.len && inl_punct(s[i + 1]) { return (s[i + 1], i + 2) }
    (s[i], i + 1)
}

/// An address is recognized in text whose escapes are already resolved, so `a\\_b@c.de` is one
/// address. The returned span is in source bytes, backslashes included.
@overflow(wrap)
priv fn auto_email_at(s: [u8], mail: u64, from: u64) -> AutoHit {
    let at = auto_char_start(s, from, mail)
    let st = at
    while st > from && auto_local_byte(s[st - 1]) { st = auto_char_start(s, from, st - 1) }
    if st == at { return AUTO_NONE }
    let i = mail + 1
    let segment = i
    let dot = false
    while i < s.len {
        let (b, next) = auto_char(s, i)
        if b == '.' {
            let (after, _) = auto_char(s, next)
            if i == segment || !email_domain_byte(after) { break }
            dot = true
            segment = next
        } else if !email_domain_byte(b) { break }
        i = next
    }
'''),
('''            while i < s.len {
                let b = s[i]
                if std.text.is_ascii_alnum(b) || b == '@' { i += 1 }
                else if b == '.' && i + 1 < s.len && std.text.is_ascii_alnum(s[i + 1]) { i += 1 }
                else { break }
            }
''','''            while i < s.len {
                let (b, next) = auto_char(s, i)
                let (after, _) = auto_char(s, next)
                if std.text.is_ascii_alnum(b) || b == '@' || (b == '.' && std.text.is_ascii_alnum(after)) { i = next }
                else { break }
            }
'''),
('''        while st > from && auto_local_byte(s[st - 1u64]) { st -= 1u64 }
''','''        while st > from && (auto_local_byte(s[st - 1u64]) || s[st - 1u64] == '\\\\') { st -= 1u64 }
'''),
])
sub('/pkg/md/inline.blood',[
('''    AutoWww { st: u64, en: u64 }
    Open''','''    AutoWww { st: u64, en: u64 }
    /// A bare address with its backslash escapes resolved into the pool.
    PoolEmail { st: u64, en: u64 }
    PoolAddr { st: u64, en: u64 }
    Open'''),
('''/// Intrusive linked-list node for''','''/// The token of a bare link. Only an address resolves backslash escapes; a URL keeps them.
@overflow(wrap)
priv fn tok_bare(sb: [u8], span: AutoHit, mut pool: Out) -> Tok {
    let en = auto_end(span)
    let kind = auto_kind(span)
    if kind is .Uri | .Www || std.bytes.find_byte(sb, span.st, en, '\\\\') == en { return tok_autolink(span) }
    let st = out_len(pool)
    let i = span.st
    while i < en {
        let (b, next) = auto_char(sb, i)
        out_byte(mut pool, b)
        i = next
    }
    if kind is .Email { .PoolEmail { st, en: out_len(pool) } } else { .PoolAddr { st, en: out_len(pool) } }
}

/// Intrusive linked-list node for'''),
('''            sc.toks.push(tok_autolink(span))
''','''            sc.toks.push(tok_bare(sb, span, mut sc.pool))
'''),
('''            .AutoWww { st, en } => emit(''','''            .PoolEmail { st, en } => emit(.Autolink { kind: .Email, text: out_view_range(inl.pool, st, en), safe: true }),
            .PoolAddr { st, en } => {
                let url = out_view_range(inl.pool, st, en)
                emit(.Autolink { kind: .Address, text: url, safe: safe_url_bytes(url) })
            }
            .AutoWww { st, en } => emit('''),
])
sub('/pkg/md/render_html.blood',[('''            .AutoWww { st, en } => {''','''            .PoolEmail { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, out_view_range(sc.pool, st, en), .Email, 0, en - st, opts, anchor) }
            .PoolAddr { st, en } => { stage_flush(mut o, buf, mut bp); html_auto(mut o, out_view_range(sc.pool, st, en), .Address, 0, en - st, opts, anchor) }
            .AutoWww { st, en } => {''')])
sub('/pkg/md/render_ansi.blood',[('''                ans_push_clean(mut o, sb[st..en])
                ans_leave(mut o, mut attrs.underline, b"\\x1b[24m")
            }
''','''                ans_push_clean(mut o, sb[st..en])
                ans_leave(mut o, mut attrs.underline, b"\\x1b[24m")
            }
            .PoolEmail { st, en } | .PoolAddr { st, en } => {
                stage_flush(mut o, buf, mut bp)
                ans_enter(mut o, mut attrs.underline, b"\\x1b[4m")
                ans_push_clean(mut o, out_view_range(sc.pool, st, en))
                ans_leave(mut o, mut attrs.underline, b"\\x1b[24m")
            }
''')])
T='''test "GFM links trim punctuation, not balanced parentheses, and skip markup" {
'''
sub('/pkg/md/gfm_tests.blood',[(T,r'''/// One paragraph holding `pre`, a mailto link to `addr`, and `post`.
priv fn mail_line(pre: str, addr: str, post: str) -> str {
    "<p>$pre<a href=\"mailto:$addr\">$addr</a>$post</p>\n"
}

test "GFM addresses are matched after backslash escapes are resolved, as cmark-gfm does" {
    assert github(r"a\_b@c.de") == mail_line("", "a_b@c.de", "")
    assert github(r"foo\+@bar.example.com") == mail_line("", "foo+@bar.example.com", "")
    assert github(r"see \_a\.b\-c@d.ef.") == mail_line("see ", "_a.b-c@d.ef", ".")
    assert github(r"a_b\_c_d@e.fg") == mail_line("", "a_b_c_d@e.fg", "")
    assert github(r"a\@b\-c\.de x") == mail_line("", "a@b-c.de", " x")
    assert github(r"*a\_b@c.de*") == "<p><em><a href=\"mailto:a_b@c.de\">a_b@c.de</a></em></p>\n"
    // The `ww` probe must also step back over an escape, with and without an earlier code span.
    assert github(r"x a\_ww@b.de y") == mail_line("x ", "a_ww@b.de", " y")
    assert github(r"`x` a\_ww@b.de") == mail_line("<code>x</code> ", "a_ww@b.de", "")
    // An escaped backslash is a literal one, and an escaped byte outside the address ends it.
    assert github(r"a\\_b@c.de") == mail_line(r"a\", "_b@c.de", "")
    assert github(r"a\\\_b@c.de") == mail_line(r"a\", "_b@c.de", "")
    assert github(r"a\*b@c.de\!") == mail_line("a*", "b@c.de", "!")
    assert github(r"a@b.de\_") == "<p>a@b.de_</p>\n"
    // Explicit schemes keep their label; a URL keeps its backslashes.
    assert github(r"mailto:a\_b@c.de") == "<p><a href=\"mailto:a_b@c.de\">mailto:a_b@c.de</a></p>\n"
    assert github(r"xmpp:a\_b@c.de/x\.y") == "<p><a href=\"xmpp:a_b@c.de/x.y\">xmpp:a_b@c.de/x.y</a></p>\n"
    assert github(r"https://a.b/x\_y") == "<p><a href=\"https://a.b/x%5C_y\">https://a.b/x\\_y</a></p>\n"
    // Inside a link label the escape is ordinary text, and CommonMark has no bare addresses.
    assert github(r"[a\_b@c.de](x)") == "<p><a href=\"x\">a_b@c.de</a></p>\n"
    assert common(r"a\_b@c.de") == "<p>a_b@c.de</p>\n"
    let cells = github("| a\\_b@c.de |\n|---|\n| x\\_ww@c.de |\n")
    assert cells.contains("<th><a href=\"mailto:a_b@c.de\">a_b@c.de</a></th>")
    assert cells.contains("<td><a href=\"mailto:x_ww@c.de\">x_ww@c.de</a></td>")
}

'''+T)])
sub('/pkg/md/inline/emit.blood',[('''        .Delim { slot } => out_repeat(mut o, sc.delims[slot].ch''','''        .PoolEmail { st, en } | .PoolAddr { st, en } => emit_plain_bytes(mut o, out_view_range(sc.pool, st, en), mode),
        .Delim { slot } => out_repeat(mut o, sc.delims[slot].ch''')])
