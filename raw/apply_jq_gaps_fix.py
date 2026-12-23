import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")

def load(rel):
    p = os.path.join(base, rel)
    if not os.path.exists(p + ".orig"):
        shutil.copy(p, p + ".orig")
    return p, open(p, encoding="utf-8").read()

def save(p, s):
    open(p, "w", encoding="utf-8").write(s)

def rep(s, old, new, cnt=1):
    assert s.count(old) == cnt, "expected %d got %d: %r" % (cnt, s.count(old), old[:80])
    return s.replace(old, new, cnt)

# ---- query.blood: Formatter.Urid, Builtin.StrIndices, EXTENSIONS, builtin_name
p, s = load("query.blood")
s = rep(s, "priv enum Formatter { Text, Json, Html, Uri, Csv, Tsv, Sh, Base64, Base64d }",
           "priv enum Formatter { Text, Json, Html, Uri, Urid, Csv, Tsv, Sh, Base64, Base64d }")
s = rep(s, "    Toboolean,\n    Trimstr,\n}\n",
           "    Toboolean,\n    Trimstr,\n    StrIndices,\n}\n")
s = rep(s, "priv const EXTENSIONS: [Spec; 2] = [\n    Spec { kind: .LeafPaths, arity: 0 },\n    Spec { kind: .RecurseDown, arity: 0 },\n]",
           "priv const EXTENSIONS: [Spec; 3] = [\n    Spec { kind: .LeafPaths, arity: 0 },\n    Spec { kind: .RecurseDown, arity: 0 },\n    Spec { kind: .StrIndices, arity: 1 },\n]")
s = rep(s, '''    if kind is Builtin.InStream { "IN" }
    else if kind is Builtin.IndexStream { "INDEX" }
    else if kind is Builtin.JoinIndex { "JOIN" }''',
           '''    if kind is Builtin.InStream { "IN" }
    else if kind is Builtin.IndexStream { "INDEX" }
    else if kind is Builtin.JoinIndex { "JOIN" }
    else if kind is Builtin.StrIndices { "_strindices" }''')
save(p, s)

# ---- query/primary.blood: @urid parsed
p, s = load("query/primary.blood")
s = rep(s, '        else if w == "uri" { .Some(Formatter.Uri) }\n',
           '        else if w == "uri" { .Some(Formatter.Uri) }\n        else if w == "urid" { .Some(Formatter.Urid) }\n')
save(p, s)

# ---- builtins/formats.blood: @urid decoder
p, s = load("builtins/formats.blood")
s = rep(s, "        Formatter.Uri => {\n            let s: str = \"\"\n            std.enc.push_percent(mut s, text_of(v), std.enc.PercentSet.Component)\n            out.push_str(s)\n        },\n",
           "        Formatter.Uri => {\n            let s: str = \"\"\n            std.enc.push_percent(mut s, text_of(v), std.enc.PercentSet.Component)\n            out.push_str(s)\n        },\n        Formatter.Urid => push_urid(mut out, text_of(v))?,\n")
s = rep(s, "/// `@base64d` matching jq's decoder:",
           '''/// `@urid` (jq 1.8): percent-decode the tostring'd input, then require valid UTF-8. jq reports a
/// type error on the tostring'd input for a malformed `%XX` escape or a non-UTF-8 result.
priv fn hex_nibble(b: u8) -> Option<u8> {
    if 48u8 <= b && b <= 57u8 { .Some(b - 48u8) }
    else if 97u8 <= b && b <= 102u8 { .Some(b - 87u8) }
    else if 65u8 <= b && b <= 70u8 { .Some(b - 55u8) }
    else { .None }
}

priv fn push_urid(mut out: std.bytes.Bytes, s: str) fails { Fault } {
    let decoded: buf<u8> = std.buf.new<u8>()
    let i: u64 = 0u64
    let bad: bool = false
    while i < s.len {
        let c: u8 = s.byte(i)
        if c != 37u8 {
            decoded.push(c)
            i = i + 1u64
        } else {
            if i + 2u64 >= s.len { bad = true; break }
            match hex_nibble(s.byte(i + 1u64)) {
                .Some(hi) => match hex_nibble(s.byte(i + 2u64)) {
                    .Some(lo) => {
                        decoded.push((hi << 4) | lo)
                        i = i + 3u64
                    },
                    .None => { bad = true; break },
                },
                .None => { bad = true; break },
            }
        }
    }
    let valid: Option<str> = if bad {
        .None
    } else {
        try {
            Option.Some { value: std.text.from_utf8_slice(decoded.view_of())? }
        } catch {
            std.Malformed { .. } => .None,
        }
    }
    let .Some(text) = valid else {
        fail runtime("${describe(Value.Str(s.clone()))} is not a valid uri encoding")
    }
    out.push_str(text)
}

/// `@base64d` matching jq's decoder:''')
save(p, s)

# ---- value/access.blood: jq's type_error preview buffer is 30 bytes (29 used)
p, s = load("value/access.blood")
s = rep(s, '    "${type_name(v)} (${preview_json(v, 14)})"\n',
           '    "${type_name(v)} (${preview_json(v, 29)})"\n')
save(p, s)

# ---- stdlib/collections_dates.blood: bsearch error + _strindices
p, s = load("stdlib/collections_dates.blood")
s = rep(s, '''        other => {
            empty_indexable(other)?;
            num_value(-1)
        },''',
           '''        other => fail runtime("${describe(other)} cannot be searched from"),''')
anchor = '''/// True iff every element is a flat scalar with strictly transitive, reflexive `value_eq`'''
add = '''/// jq's `_strindices` C builtin: every occurrence (overlapping) as Unicode scalar offsets, with
/// jq's type_error text on whichever operand is not a string.
priv fn strindices_value(input: Value, arg: Value) -> Value fails { Fault } {
    let hay: str = match input {
        Value.Str { value } => value,
        other => fail runtime("${describe(other)} cannot be searched, as it is not a string"),
    }
    let needle: str = match arg {
        Value.Str { value } => value,
        other => fail runtime("${describe(other)} is not a string"),
    }
    let hits: Vec<u64> = Vec.new()
    string_indices(hay, needle, mut hits)
    let items: buf<Value> = std.buf.new<Value>()
    for hit in hits { items.push(num_value(hit.to_i64())) }
    list_of(move items)
}

'''
s = rep(s, anchor, add + anchor)
save(p, s)

# ---- builtins.blood: dispatch _strindices
p, s = load("builtins.blood")
s = rep(s, '        .Bsearch => bsearch(input, arg)?,\n',
           '        .Bsearch => bsearch(input, arg)?,\n        .StrIndices => strindices_value(input, arg)?,\n')
save(p, s)

print("jq gaps patch applied")
