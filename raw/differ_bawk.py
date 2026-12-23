import os, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BAWK = os.path.join(TOOLS, "bin-bawk", "bawk.exe")
GAWK = r"C:\Program Files\Git\usr\bin\gawk.exe"

def run(exe, args, inp):
    try:
        p = subprocess.run([exe] + args, input=inp, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=20)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

DATA = b"alpha 10 3.5\nbeta 2 -1\n\ngamma 30 x\n  delta   4   0.25\n"
CSV = b"a,1,2.5\nb,2,3.5\nc,,4\n"
TXT = b"the quick brown fox\njumps over the lazy dog\n"

cases = [
    ("fields_sum", ["{ s += $2 } END { print s }"], DATA),
    ("nf", ["{ print NF, $1, $NF }"], DATA),
    ("assign_field", ["{ $2 = $2 \"+\"; print }"], DATA),
    ("assign_nf", ["{ NF = 2; print; print NF }"], DATA),
    ("assign_5", ["{ $5 = \"five\"; print; print NF }"], DATA),
    ("dollar0_assign", ["{ $0 = toupper($0); print $1 }"], DATA),
    ("ofs", ["BEGIN { OFS = \"|\" } { $1 = $1; print }"], CSV),
    ("ors", ["BEGIN { ORS = \";\" } { print $1 }"], CSV),
    ("uninit", ["{ print x + 0, \"[\" x \"]\", length(x) }"], DATA),
    ("numeric_string", ["BEGIN { print (\"10\" < \"9\"), (10 < 9), (\"10\" + 0 < \"9\") }"], b""),
    ("compare_num_str", ["{ if ($2 > 9) print $1 \" big\"; else print $1 \" small\" }"], DATA),
    ("substr", ["{ print substr($1, 2, 3), substr($1, 0, 2), substr($1, 5), substr($1, -1) }"], DATA),
    ("substr_frac", ["BEGIN { print substr(\"abcdef\", 2.7, 2.3) }"], b""),
    ("index", ["{ print index($1, \"a\"), index($1, \"zz\") }"], DATA),
    ("length", ["{ print length, length(), length($1) }"], DATA),
    ("length_arr", ["BEGIN { a[1]; a[2]; print length(a) }"], b""),
    ("sprintf_fmt", ["BEGIN { printf \"%d|%5.2f|%s|%c|%e|%g|%o|%x|%%\\n\", 3.9, 3.14159, \"s\", 65, 1234.5, 0.00001234, 64, 255 }"], b""),
    ("sprintf_neg", ["BEGIN { printf \"%d|%x|%o|%5.1f\\n\", -3, -1, -1, -2.55 }"], b""),
    ("sprintf_round", ["BEGIN { printf \"%.0f %.0f %.0f %.0f\\n\", 0.5, 1.5, 2.5, 3.5 }"], b""),
    ("printf_star", ["BEGIN { printf \"%*.*f\\n\", 8, 2, 3.14159 }"], b""),
    ("printf_pct_s_str", ["BEGIN { printf \"%s\\n\", 1/3 }"], b""),
    ("printf_i", ["BEGIN { printf \"%i\\n\", 42 }"], b""),
    ("ofmt", ["BEGIN { OFMT = \"%.2f\"; print 3.14159, 2.0, 1e6 }"], b""),
    ("convfmt", ["BEGIN { CONVFMT = \"%.2g\"; x = 3.14159; print x \"\" }"], b""),
    ("print_num", ["BEGIN { print 0.1 + 0.2, 1/3, 1e20, -0 }"], b""),
    ("mod", ["BEGIN { print 7 % 3, -7 % 3, 7 % -3, 7.5 % 2 }"], b""),
    ("pow", ["BEGIN { print 2 ^ 10, 2 ** 10, 2 ^ 0.5 }"], b""),
    ("incr", ["BEGIN { x = 5; print x++, x, ++x, x--, --x }"], b""),
    ("ternary", ["BEGIN { print (1 ? \"a\" : \"b\"), (0 ? \"a\" : \"b\") }"], b""),
    ("in_op", ["BEGIN { a[\"x\"] = 1; print (\"x\" in a), (\"y\" in a), ((1,2) in b) }"], b""),
    ("delete", ["BEGIN { a[1] = 1; a[2] = 2; delete a[1]; print (1 in a), (2 in a); delete a; print length(a) }"], b""),
    ("subsep", ["BEGIN { a[1,2] = 3; for (k in a) { split(k, p, SUBSEP); print p[1], p[2] } }"], b""),
    ("gsub_amp", ["BEGIN { s = \"abc\"; gsub(/b/, \"[&]\", s); print s }"], b""),
    ("gsub_amp_esc", ["BEGIN { s = \"abc\"; gsub(/b/, \"[\\\\&]\", s); print s }"], b""),
    ("sub_amp", ["BEGIN { s = \"abc\"; sub(/b/, \"&&\", s); print s }"], b""),
    ("gsub_empty", ["BEGIN { s = \"abc\"; n = gsub(//, \"X\", s); print s, n }"], b""),
    ("gsub_empty_re", ["BEGIN { s = \"abc\"; n = gsub(/a*/, \"X\", s); print s, n }"], b""),
    ("sub_target0", ["{ sub(/alpha/, \"A\"); print }"], DATA),
    ("sub_field", ["{ sub(/a/, \"A\", $1); print $1, $0 }"], DATA),
    ("gsub_return", ["BEGIN { s = \"aaa\"; print gsub(/a/, \"b\", s), s }"], b""),
    ("match", ["BEGIN { print match(\"hello world\", /wor/), RSTART, RLENGTH }"], b""),
    ("match_nomatch", ["BEGIN { print match(\"hello\", /zz/), RSTART, RLENGTH }"], b""),
    ("match_dyn", ["BEGIN { r = \"w.r\"; print match(\"hello world\", r), RSTART, RLENGTH }"], b""),
    ("split_basic", ["BEGIN { n = split(\"a:b:c\", p, \":\"); print n, p[1], p[3] }"], b""),
    ("split_regex", ["BEGIN { n = split(\"a1b22c\", p, /[0-9]+/); print n, p[1], p[2], p[3] }"], b""),
    ("split_empty_fs", ["BEGIN { n = split(\"abc\", p, \"\"); print n, p[2] }"], b""),
    ("split_space", ["BEGIN { n = split(\"  a  b \", p); print n, \"[\" p[1] \"]\", \"[\" p[2] \"]\" }"], b""),
    ("fs_regex", ["-F", "[,:]+", "{ print NF, $2 }"], b"a,b:c,d\n"),
    ("fs_regex_prog", ["BEGIN { FS = \"[,:]+\" } { print NF, $2 }"], b"a,b:c,d\n"),
    ("fs_single_char_meta", ["-F", "|", "{ print NF, $2 }"], b"a|b|c\n"),
    ("fs_tab", ["-F", "\\t", "{ print NF, $2 }"], b"a\tb\tc\n"),
    ("fs_empty", ["-F", "", "{ print NF, $2 }"], b"abc\n"),
    ("fs_change", ["NR == 1 { FS = \",\" } { print NF }"], b"a b c\nd,e,f\n"),
    ("nr_fnr", ["{ print NR, FNR }"], b"x\ny\n"),
    ("range", ["/quick/,/lazy/ { print NR, $0 }"], TXT),
    ("pattern_re", ["/brown|dog/ { print }"], TXT),
    ("neg_pattern", ["!/o/ { print \"no o:\", $0 }"], TXT),
    ("next", ["/quick/ { next } { print }"], TXT),
    ("begin_end_order", ["BEGIN { print \"B\" } END { print \"E\", NR } { print }"], b"x\ny\n"),
    ("func", ["function f(x, y) { return x * y + 1 } BEGIN { print f(3, 4), f(2) }"], b""),
    ("recursion", ["function fact(n) { return n <= 1 ? 1 : n * fact(n-1) } BEGIN { print fact(6) }"], b""),
    ("local_vars", ["function f(a, b) { b = a + 1; return b } BEGIN { b = 9; print f(1), b }"], b""),
    ("concat_num", ["BEGIN { print 1 \" \" 2, 1 2, 1 -2 }"], b""),
    ("print_gt_redir_tty", ["BEGIN { print \"a\" > \"/dev/null\"; print \"b\" }"], b""),
    ("unary_plus", ["BEGIN { print +\"3.5abc\", -\"2x\" }"], b""),
    ("string_escape", ["BEGIN { print \"a\\tb\\nc\\\\d\\\"e\\/f\\061\" }"], b""),
    ("regex_escape_d", ["BEGIN { print (\"a1\" ~ /\\d/), (\"a1\" ~ /[0-9]/), (\"aé\" ~ /\\w/), (\"aé\" ~ /./) }"], b""),
    ("range_expr_regex", ["BEGIN { print (\"abc\" ~ \"b\"), (\"abc\" !~ \"z\") }"], b""),
    ("tilde_dyn", ["BEGIN { p = \"^a.c$\"; print (\"abc\" ~ p) }"], b""),
    ("exit_code", ["BEGIN { exit 3 }"], b""),
    ("exit_end", ["BEGIN { exit 3 } END { print \"end\", NR; exit }"], b"x\n"),
    ("rs_para", ["BEGIN { RS = \"\" } { print NR, NF, $1 }"], b"a b\nc d\n\n\ne f\n"),
    ("rs_char", ["BEGIN { RS = \":\" } { print NR, \"[\" $0 \"]\" }"], b"a:b:c"),
    ("rs_regex", ["BEGIN { RS = \"[0-9]+\" } { print NR, $0 }"], b"aa11bb22cc"),
    ("v_escape", ["-v", "x=a\\tb", "BEGIN { print length(x), x }"], b""),
    ("argv", ["BEGIN { print ARGC, ARGV[1] }"], b""),
    ("printf_no_newline", ["BEGIN { printf \"%s\", \"x\" }"], b""),
    ("inf_nan", ["BEGIN { print 1e308 * 10, -1e308 * 10, (0/0) }"], b""),
    ("big_int_prec", ["BEGIN { print 9007199254740993, 9007199254740993 + 1 }"], b""),
    ("hex_input", ["BEGIN { print \"0x10\" + 0, \"1e3\" + 0, \" 5 \" + 0, \"5x\" + 0 }"], b""),
    ("field_str_num", ["{ if ($2 == \"10\") print \"str_eq\"; if ($2 == 10) print \"num_eq\" }"], DATA),
    ("dollar_expr", ["{ i = 1; print $(i + 1), $i++ }"], DATA),
    ("regex_slash_in_class", ["BEGIN { print (\"a/b\" ~ /[/]/), (\"a]b\" ~ /[]]/) }"], b""),
    ("anchor_multi", ["BEGIN { print (\"a\\nb\" ~ /^b/), (\"a\\nb\" ~ /a$/), (\"a\\nb\" ~ /^b/m) }"], b""),
    ("unicode_len", ["BEGIN { print length(\"café\"), length(\"é\") }"], b""),
    ("unicode_substr", ["BEGIN { print substr(\"café\", 3, 2) }"], b""),
    ("toupper_lower", ["BEGIN { print toupper(\"café ab\"), tolower(\"ÀBC\") }"], b""),
    ("srand_rand", ["BEGIN { srand(1); print int(rand() * 100000) }"], b""),
    ("systime_void", ["BEGIN { print length(systime()) > 0 }"], b""),
    ("system_echo", ["BEGIN { print \"x\"; system(\"echo hi\") }"], b""),
    ("close_pipe", ["BEGIN { print \"a\" | \"cat\"; close(\"cat\") }"], b""),
    ("getline_var", ["BEGIN { while ((\"echo hello\" | getline l) > 0) print \"got\", l }"], b""),
]

mis = 0
for name, args, inp in cases:
    a = list(args)
    a2 = a
    rb, ob, eb = run(BAWK, a2, inp)
    rr, orr, er = run(GAWK, a2, inp)
    same = (rb == rr and ob == orr)
    if not same:
        mis += 1
        print(f"DIFF {name:22s} rc={rb}/{rr}")
        print(f"   bawk out={ob[:200]!r} err={eb[:200]!r}")
        print(f"   gawk out={orr[:200]!r} err={er[:200]!r}")
print(f"\ntotal={len(cases)} diffs={mis}")
