import sys
p=sys.argv[1]; s=open(p).read()
def r(a,b):
    global s
    assert s.count(a)==1,(s.count(a),a); s=s.replace(a,b)
helpers='''/// Whether the `.` at `dot` is followed only by the `_` run that ends the word, as in `_a@b.co._`.
/// That run can close emphasis, so the period is punctuation and not part of the domain.
@inline @overflow(wrap)
priv fn dot_before_closer(s: [u8], dot: u64) -> bool {
    let i = dot + 1
    while i < s.len && s[i] == '_' { i += 1 }
    i > dot + 1 && (i == s.len || !email_domain_byte(s[i]))
}

/// Whether an address holds a `_` that may be an emphasis delimiter: one without an ASCII
/// alphanumeric byte on both sides inside the address.
@inline @overflow(wrap)
priv fn mail_touches_delim(s: [u8], hit: AutoHit) -> bool {
    let en = auto_end(hit)
    for i in hit.st..en {
        if s[i] == '_' && (i == hit.st || i + 1 >= en || !std.text.is_ascii_alnum(s[i - 1]) || !std.text.is_ascii_alnum(s[i + 1])) { return true }
    }
    false
}

'''
if 'dot_before_closer' not in s:
    r('/// An address is recognized in text whose escapes',helpers+'/// An address is recognized in text whose escapes')
r('if i == segment || !email_domain_byte(after) { break }','if i == segment || !email_domain_byte(after) || dot_before_closer(s, next - 1) { break }')
r('''    if !dot || i == segment || !std.text.is_ascii_alnum(s[i - 1]) { return AUTO_NONE }
''','''    let last = i
    while last > segment && s[last - 1] == '_' { last -= 1 }
    if !dot || last == segment || !std.text.is_ascii_alnum(s[last - 1]) { return AUTO_NONE }
''')
open(p,'w').write(s)
