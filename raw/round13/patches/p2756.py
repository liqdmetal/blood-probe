import re,sys
R=sys.argv[1]
def sub(path, pairs):
    s=open(R+path,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1,(path,a[:70],s.count(a))
        s=s.replace(a,b)
    open(R+path,'w',encoding='utf-8').write(s)
p='/apps/bgrep/pattern.blood'
s=open(R+p,encoding='utf-8').read()
a=s.index("/// One open group's `(?x)`")
b=s.index("/// Up to `max_digits` hex digits")
c=s.index("/// Escapes that name a class, an assertion")
d=s.index("/// Joins multiple regex patterns as")
new_head='''/// The two facts ripgrep's `AstAnalysis` reads from a pattern for smart case: whether it names
/// any literal scalar, and whether any of those is uppercase. Class names, assertions, group
/// names and flag letters are neither.
@derive(Copy)
priv struct CaseFacts {
    priv literal: bool = false,
    priv upper: bool = false,
}

@inline
priv fn CaseFacts.see(mut facts: CaseFacts, upper: bool) {
    facts.literal = true
    if upper { facts.upper = true }
}

/// Records the literal scalar at `at` and returns the next byte.
@inline
priv fn CaseFacts.see_at(mut facts: CaseFacts, pat: str, at: u64) -> u64 {
    let (up, step) = scalar_is_upper(pat, at)
    CaseFacts.see(mut facts, up)
    at + step
}

/// The byte after the first `end` at or past `from`, else the pattern's length.
@inline
priv fn case_skip_past(pat: str, from: u64, end: u8) -> u64 {
    let i: u64 = from
    while i < pat.len && pat.byte(i) != end { i += 1 }
    if i < pat.len { i + 1 } else { pat.len }
}

/// Whether `(?x)` drops `b` from the pattern.
@inline
priv fn case_x_space(b: u8) -> bool { b == ' ' || (b >= 9u8 && b <= 13u8) }

/// One open group's `(?x)` whitespace/comment scope for [[case_facts]].
@derive(Copy)
priv struct CaseScope { priv x_mode: bool }

'''
new_scan='''/// Escapes that name a class or an assertion: never a literal scalar. The control escapes
/// (`\\n`, `\\t`, ...) do name one.
@inline
priv fn case_names_no_literal(b: u8) -> bool {
    (b == 'd' || b == 'D' || b == 'w' || b == 'W' || b == 's' || b == 'S')
        || (b == 'b' || b == 'B' || b == 'A' || b == 'z' || b == '<' || b == '>')
}

/// One `\\` escape at `at`: records its literal, if it names one, and returns the next byte.
priv fn case_escape(pat: str, at: u64, mut facts: CaseFacts) -> u64 {
    let n: u64 = pat.len
    if at + 1 >= n { return n }
    let b: u8 = pat.byte(at + 1)
    let braced: bool = at + 2 < n && pat.byte(at + 2) == '{'
    if b == 'p' || b == 'P' {
        if braced { return case_skip_past(pat, at + 3, '}') }
        return if at + 2 < n { at + 2 + std.text.scalar_len(pat.byte(at + 2)) } else { n }
    }
    if b == 'x' || b == 'u' || b == 'U' {
        let digits: u64 = if braced || b == 'U' { 8 } else if b == 'u' { 4 } else { 2 }
        let (v, end, _) = case_hex_scalar(pat, if braced { at + 3 } else { at + 2 }, digits)
        CaseFacts.see(mut facts, scalar_is_upper_val(v))
        return if braced { case_skip_past(pat, end, '}') } else { end }
    }
    if case_names_no_literal(b) {
        // `\\b{start}` and its kin name an assertion inside the braces.
        return if b == 'b' && braced { case_skip_past(pat, at + 3, '}') } else { at + 2 }
    }
    CaseFacts.see_at(mut facts, pat, at + 1)
}

/// One `[...]` class at `at`, nested classes included. Members and range endpoints are literals;
/// `\\p{...}`, `\\w`, `[:posix:]` and the `&&`/`--`/`~~` operators are not. Returns the byte past the
/// closing `]`.
priv fn case_class(pat: str, at: u64, x_mode: bool, mut facts: CaseFacts) -> u64 {
    let n: u64 = pat.len
    let i: u64 = at
    let depth: u64 = 0
    while i < n {
        let c: u8 = pat.byte(i)
        let next: u8 = if i + 1 < n { pat.byte(i + 1) } else { 0u8 }
        if c == '\\\\' {
            i = case_escape(pat, i, mut facts)
        } else if c == '[' && depth > 0 && next == ':' {
            i = case_skip_past(pat, i, ']')
        } else if c == '[' {
            depth += 1
            i += 1
            if i < n && pat.byte(i) == '^' { i += 1 }
            // A leading run of `-`, or a `]` right after the opener, is a member.
            if i < n && pat.byte(i) == ']' {
                CaseFacts.see(mut facts, false)
                i += 1
            }
            while i < n && pat.byte(i) == '-' {
                CaseFacts.see(mut facts, false)
                i += 1
            }
        } else if c == ']' {
            depth -= 1
            i += 1
            if depth == 0 { return i }
        } else if (c == '&' || c == '-' || c == '~') && next == c {
            i += 2
        } else if x_mode && case_x_space(c) {
            i += 1
        } else if x_mode && c == '#' {
            i = case_skip_past(pat, i, NL)
        } else {
            i = CaseFacts.see_at(mut facts, pat, i)
        }
    }
    n
}

'''
flag=s[s.index("/// Whether `b` is an inline flag letter"):s.index("/// Whether `pat` holds an uppercase literal")]
new_main='''/// Records the literals of `pat` that ripgrep 16.0.0's smart case sees: plain and escaped scalars
/// and class members count regardless of inline `(?i)` or `(?i:...)`, while metacharacters,
/// repetition bounds, class names, group names, flag letters and `(?x)` comments do not.
/// `pat` must be one the regex engine accepts.
priv fn case_facts(pat: str, mut facts: CaseFacts) {
    let n: u64 = pat.len
    let stack: buf<CaseScope> = std.buf.new<CaseScope>()
    let x_mode: bool = false
    let i: u64 = 0
    while i < n && !facts.upper {
        let c: u8 = pat.byte(i)
        if x_mode && c == '#' {
            i = case_skip_past(pat, i, NL)
        } else if x_mode && case_x_space(c) {
            i += 1
        } else if c == '\\\\' {
            i = case_escape(pat, i, mut facts)
        } else if c == '[' {
            i = case_class(pat, i, x_mode, mut facts)
        } else if c == '{' {
            i = case_skip_past(pat, i, '}')
        } else if c == '.' || c == '^' || c == '$' || c == '|' || c == '*' || c == '+' || c == '?' {
            i += 1
        } else if c == ')' {
            if stack.len() > 0 {
                let f: CaseScope = stack.pop()
                x_mode = f.x_mode
            }
            i += 1
        } else if c == '(' && i + 1 < n && pat.byte(i + 1) == '?' {
            let kind: u8 = if i + 2 < n { pat.byte(i + 2) } else { 0u8 }
            if kind == 'P' || kind == '<' {
                stack.push(CaseScope { x_mode })
                i = case_skip_past(pat, i, '>')
            } else {
                let j: u64 = i + 2
                let negate: bool = false
                let next_x: bool = x_mode
                while j < n && case_flag_char(pat.byte(j)) {
                    let f: u8 = pat.byte(j)
                    if f == '-' { negate = true } else if f == 'x' { next_x = !negate }
                    j += 1
                }
                if j < n && pat.byte(j) == ':' { stack.push(CaseScope { x_mode }) }
                x_mode = next_x
                i = if j < n { j + 1 } else { n }
            }
        } else if c == '(' {
            stack.push(CaseScope { x_mode })
            i += 1
        } else {
            i = CaseFacts.see_at(mut facts, pat, i)
        }
    }
}

/// Smart case for a pattern set, as ripgrep decides it. The default engine folds when the set has
/// a literal and no uppercase one; PCRE2 folds unless a scalar outside `\\` escapes is uppercase. A
/// set the default engine refuses stays case-sensitive, and `--auto-hybrid-regex` hands a set
/// that needs PCRE2 to PCRE2 whole.
priv fn smart_case_folds(patterns: [str], fixed: bool, engine: RegexEngine) -> bool {
    let facts: CaseFacts = CaseFacts {}
    let pcre: bool = !fixed && engine is RegexEngine.Pcre2
    if !fixed && !pcre {
        for p in patterns {
            if !needs_regex(p) { continue }
            let refused: bool = try { let _ = regex.analyze_runtime(p)?; false } catch { regex.Refused { .. } => true }
            if refused {
                if !(engine is RegexEngine.Auto) || !regex.needs_pcre(p) { return false }
                pcre = true
            }
        }
    }
    for p in patterns {
        if pcre {
            if has_upper_pcre_literal(p) { return false }
        } else if !fixed && needs_regex(p) {
            case_facts(p, mut facts)
        } else {
            let i: u64 = 0
            while i < p.len && !facts.upper { i = CaseFacts.see_at(mut facts, p, i) }
        }
    }
    pcre || (facts.literal && !facts.upper)
}

/// Resolves the effective case-folding flag once every flag and pattern has been collected.
pub fn resolve_case(mode: CaseMode, patterns: [str], fixed: bool, engine: RegexEngine) -> bool {
    match mode {
        .Sensitive => false,
        .Insensitive => true,
        .Smart => smart_case_folds(patterns, fixed, engine),
    }
}

'''
s=s[:a]+new_head+s[b:c]+new_scan+flag+new_main+s[d:]
s=s.replace("/// Smart-case uppercase literal scanning and","/// Smart-case literal scanning and")
open(R+p,'w',encoding='utf-8').write(s)
sub('/apps/bgrep/README.md',[("Case-insensitive unless the pattern has an uppercase letter","Case-insensitive when the pattern has a literal and none of its literals is uppercase (`\\p{Lu}` and `[[:upper:]]` are not literals)")])
sub('/apps/bgrep/matching_tests.blood',[
('test "smart-case disables folding for uppercase properties (\\\\p{Lu}, \\\\p{Lt}, \\\\P{Lu}) via regex.analyze" {','test "smart-case folds on literals only: classes neither enable nor block folding" {'),
('    assert !argv_opts(["-S", "foo[\\\\p{Lu}]"])?.ignore_case\n    assert !argv_opts(["-S", "foo\\\\p{Lu}"])?.ignore_case\n    assert argv_opts(["-S", "[\\\\p{Ll}]"])?.ignore_case\n    // POSIX bracket classes and `\\\\p{Uppercase}` compile and feed smart-case accurately.\n',
 '''    for pat in [r"foo[\\p{Lu}]", r"foo\\p{Lu}", r"foo[[:upper:]]", r"\\p{Lu}|x", r"[\\p{Lu}-]", r"[]\\w]", r"\\x61", r"\\n", r"(?x: \\w \\. )", r"\\p{Lu}{2}a", r"\\b{start}x", r"\\.", "é"] {
        assert argv_opts(["-S", pat.clone()])?.ignore_case
    }
    for pat in [r"[\\p{Ll}]", r"\\p{Ll}", r"\\pL", r"\\P{Ll}", r"\\w+\\s\\d", r"^.*$", r"\\w{2,3}?", r"\\b{start-half}\\w", r"\\<\\w\\>", r"[\\w--\\d]", r"[\\w&&[^\\d]]", r"(?P<name>\\w)", r"(?<name>\\w)", r"(?x) \\w # note\\n", r"(?i)\\w", r"foo\\x41", r"[A-z]", r"\\p{Ll}É"] {
        assert !argv_opts(["-S", pat.clone()])?.ignore_case
    }
    // One literal anywhere in the pattern set decides for the whole set.
    assert argv_opts(["-S", "-e", r"\\p{Ll}", "-e", "foo"])?.ignore_case
    assert !argv_opts(["-S", "-e", r"\\p{Ll}", "-e", r"\\d"])?.ignore_case
    assert !argv_opts(["-S", "-e", "foo", "-e", "Bar"])?.ignore_case
    // PCRE2 keeps ripgrep's plain scan: no literal is needed, and property names count.
    assert argv_opts(["-S", "-P", r"\\w"])?.ignore_case
    assert !argv_opts(["-S", "-P", r"foo\\p{Lu}"])?.ignore_case
    assert argv_opts(["-S", "--auto-hybrid-regex", "-e", r"\\w(?=x)", "-e", r"\\d"])?.ignore_case
    // POSIX bracket classes and `\\\\p{Uppercase}` compile and feed smart-case accurately.
'''),
('    assert argv_opts(["-S", "[[:lower:]]"])?.ignore_case\n','    assert !argv_opts(["-S", "[[:lower:]]"])?.ignore_case\n'),
('argv_opts(["-S", "[[:lower:]]"])?)? == "a.txt:1:abc\\na.txt:2:ABC\\n"','argv_opts(["-S", "[[:lower:]]"])?)? == "a.txt:1:abc\\n"'),
('argv_opts(["-S", "foo\\\\p{Lu}"])?)? == "a.txt:1:fooA\\n"','argv_opts(["-S", "foo\\\\p{Lu}"])?)? == "a.txt:1:fooA\\na.txt:2:FOOA\\na.txt:3:fooa\\na.txt:4:FOOa\\n"\n    assert whole_out("fooA\\nabc\\nABC\\n", argv_opts(["-S", r"\\P{Ll}"])?)? == "a.txt:1:fooA\\na.txt:3:ABC\\n"'),
('    assert argv_opts(["-S", "(?i)[\\\\p{Lu}]"])?.ignore_case\n','    assert !argv_opts(["-S", "(?i)[\\\\p{Lu}]"])?.ignore_case\n'),
])
sub('/apps/bgrep/matching_tests.blood',[
('    assert !argv_opts(["-S", "[]\\\\p{Lu}]"])?.ignore_case\n    assert !argv_opts(["-S", "[^]\\\\p{Lu}]"])?.ignore_case\n','    // The leading `]` is a literal member.\n    assert argv_opts(["-S", "[]\\\\p{Lu}]"])?.ignore_case\n    assert argv_opts(["-S", "[^]\\\\p{Lu}]"])?.ignore_case\n')])
sub('/apps/bgrep/output_tests.blood',[('    assert !argv_opts(["-S", "foo\\\\p{Lu}"])?.ignore_case\n','    assert argv_opts(["-S", "foo\\\\p{Lu}"])?.ignore_case\n')])
