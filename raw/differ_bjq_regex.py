import os, subprocess
TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")

def run(exe, args, inp=None):
    try:
        p = subprocess.run([exe] + args, input=inp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

# (name, JSON input string literal as jq program prefix, filter)
cases = [
    # basic regex syntax in test/match/capture/sub/gsub/scan/splits
    ("test_unicode_class", '"caf\\u00e9" | test("\\\\p{L}+")'),
    ("test_p_L", '"123abc" | test("\\\\p{L}")'),
    ("test_p_N", '"abc123" | test("\\\\p{Nd}")'),
    ("test_p_Han", '"x漢字y" | test("\\\\p{Han}")'),
    ("test_p_Greek", '"x\\u03bby" | test("\\\\p{Greek}")'),
    ("test_pL_class_mix", '"a1_" | [test("\\\\p{L}"), test("\\\\p{N}"), test("\\\\p{P}")]'),
    ("word_unicode", '"caf\\u00e9" | test("\\\\w+")'),
    ("digit_unicode", '"x\\u0660y" | test("\\\\d")'),
    ("boundary_unicode", '"\\u00e9t\\u00e9" | [match("\\b\\w+\\b"; "g") | .string]'),
    ("boundary_ascii_only", '"cafe" | [match("\\\\bcafe\\\\b") | .offset]'),
    ("case_fold_i", '"STRASSE" | test("strasse"; "i")'),
    ("case_fold_sharp_s", '"Stra\\u00dfe" | test("strasse"; "i")'),
    ("case_fold_dotted_I", '"\\u0130" | test("i"; "i")'),
    ("inline_flag_i", '"ABC" | test("(?i)abc")'),
    ("inline_flag_m", '"a\\nb" | test("^b"; "m")'),
    ("flag_s_dotall", '"a\\nb" | test("a.b"; "s")'),
    ("flag_x_extended", '"ab" | test("a b"; "x")'),
    ("flag_n", '"a" | test("a"; "n")'),
    ("flag_l", '"a" | test("a"; "l")'),
    ("flag_p", '"a\\nb" | test("a.b"; "p")'),
    ("bad_flag", '"a" | test("a"; "z")'),
    ("lookahead", '"foobar" | test("foo(?=bar)")'),
    ("neg_lookahead", '"foobaz" | test("foo(?!bar)")'),
    ("lookbehind", '"foobar" | test("(?<=foo)bar")'),
    ("neg_lookbehind", '"foobar" | test("(?<!baz)bar")'),
    ("backref", '"aa" | test("(a)\\\\1")'),
    ("named_group", '"abc" | capture("(?<x>b)")'),
    ("named_group_quote", '"abc" | capture("(?<x>b)"); .x'),
    ("named_group_perl", '"abc" | capture("(?P<x>b)")'),
    ("match_offsets", '"ab\\u00e9cd" | match("\\u00e9") | [.offset, .length]'),
    ("match_utf8_offsets", '"\\u00e9\\u00e9" | [match("\\u00e9"; "g") | .offset]'),
    ("match_captures", '"2026-12-23" | match("(\\\\d+)-(\\\\d+)-(\\\\d+)") | [.captures[] | .string]'),
    ("match_named_captures", '"2026-12" | match("(?<y>\\\\d+)-(?<m>\\\\d+)") | .captures[0].name'),
    ("match_empty_g", '"abc" | [match(""; "g") | .offset]'),
    ("match_empty_alt", '"abc" | [match("a|"; "g") | [.offset, .string]]'),
    ("scan_empty", '"abc" | [scan("")]'),
    ("scan_caps", '"a1b22c333" | [scan("(\\\\d)(\\\\d*)")]'),
    ("sub_empty", '"abc" | sub(""; "X")'),
    ("gsub_empty", '"abc" | gsub(""; "X")'),
    ("gsub_amp", '"abc" | gsub("b"; "&")'),
    ("gsub_amp_escape", '"abc" | gsub("b"; "\\\\&")'),
    ("gsub_backslash", '"abc" | gsub("b"; "x\\\\y")'),
    ("gsub_dollar_capture", '"abc" | sub("(b)"; "[\\\\1]")'),
    ("gsub_named_ref", '"abc" | sub("(?<x>b)"; "[\\\\k<x>]")'),
    ("splits_caps", '"a1b2c" | [splits("(\\\\d)")]'),
    ("split_regex", '"a1b2c" | split("\\\\d"; "")'),
    ("test_lazy", '"aaaa" | match("a+?"; "g") | .length'),
    ("test_possessive", '"aaaa" | match("a++"; "g") | .length'),
    ("atomic_group", '"aa" | test("(?>a)a")'),
    ("unicode_escape_s", '"\\u00e9" | test("\\\\u00e9")'),
    ("string_escapes", '"a.b" | test("a\\\\.b")'),
    ("char_class_neg", '"abc" | match("[^b]+"; "g") | .string'),
    ("quantifier_brace", '"aaaa" | [match("a{2,3}"; "g") | .string]'),
    ("anchors_crlf", '"a\\r\\nb" | test("a$"; "m")'),
    ("dot_h", '"a\\tb" | test("\\\\t")'),
    ("posix_class", '"abc" | test("[[:alpha:]]+")'),
    ("word_boundary_start", '"foo" | test("\\\\bfoo\\\\b")'),
    ("non_boundary", '"foobar" | test("foo\\\\B")'),
    ("dollar_before_newline", '"a\\n" | test("a$")'),
    ("dollar_m", '"a\\nb" | [match("^"; "m") | .offset]'),
    ("escape_s_in_class", '"a b" | test("[\\\\s]")'),
    ("invalid_regex", '"a" | test("(")'),
    ("regex_utf8_invalid_pattern", '"a" | test("[")'),
    ("backreference_undefined", '"a" | test("\\\\1")'),
    ("test_type_nonstring", '1 | test("1")'),
    ("test_null_input", 'null | test("")'),
    ("match_global_overlap", '"aaa" | [match("aa"; "g") | .offset]'),
    ("gsub_capture_named_and_num", '"ab" | gsub("(?<x>a)(b)"; "<\\\\k<x>2>")'),
    ("test_word_long", '"hello_world" | test("^\\\\w+$")'),
    ("test_java_class", '"a" | test("\\\\p{javaLowerCase}")'),
    ("test_script_latin", '"e" | test("\\\\p{Latin}")'),
    ("test_scx", '"a" | test("\\\\p{scx=Latin}")'),
    ("test_emoji", '"\\ud83d\\ude00" | match(".") | .length'),
    ("test_emoji_offsets", '"\\ud83d\\ude00x" | [match("."; "g") | [.offset, .length]]'),
    ("replace_backslash_seq", '"abc" | sub("b"; "\\\\n")'),
    ("match_flag_i_no_capture", '"AbC" | match("b"; "i") | .string'),
    ("test_slash_in_pattern", '"a/b" | test("a/b")'),
    ("regex_percent_escape", '"%" | test("%")'),
    ("empty_pattern", '"abc" | test("")'),
    ("class_backslash_b", '"\\b" | test("[\\\\b]")'),
    ("test_multiline_anchor_dollar", '"a\\nb\\n" | [match("$"; "g") | .offset]'),
    ("gsub_anchor", '"aaa" | gsub("^a"; "X")'),
    ("gsub_anchor_m", '"a\\na" | gsub("^a"; "X"; "m")'),
]
mis = []
for name, prog in cases:
    rb, ob, eb = run(BJQ, ["-nc", prog])
    rr, orr, er = run(JQ, ["-nc", prog])
    if rb != rr or ob != orr:
        mis.append((name, rb, rr, ob, orr, eb, er))
        print(f"MISMATCH {name:30s} rc={rb}/{rr}")
        print(f"   bjq out={ob[:120]!r} err={eb[:160]!r}")
        print(f"   jq  out={orr[:120]!r} err={er[:160]!r}")
print(f"total={len(cases)} mismatches={len(mis)}")
