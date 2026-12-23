#!/usr/bin/env python3
"""Targeted POSIX awk semantics probe: comparisons, `%`, int(), substr(), printf edges.

Runs each case through gawk (default), goawk, busybox awk and bawk2; prints a table
of cases where the three references agree with each other and bawk2 differs.
"""
import subprocess
import sys

BAWK = "/home/a3090/blood-build/tools/bawk2"
REFS = [
    ("gawk", ["/usr/bin/gawk"]),
    ("goawk", ["/home/a3090/blood-build/ref/goawk"]),
    ("bbx", ["/home/a3090/blood-build/ref/busybox", "awk"]),
]
DATA = "10 10.0 10x 1e2 0 00 +1 .5 1.\n"


def run(argv, prog, data="", extra=None):
    extra = extra or []
    p = subprocess.run(argv + extra + [prog], input=data.encode(), capture_output=True, timeout=5)
    return p.returncode, p.stdout.decode("utf-8", "replace").rstrip("\n")


CASES = []

# --- comparisons of numbers with string constants
for expr in [
    '(2 > "10")', '(2 < "10")', '(2 == "2")', '(10 == "10")', '("10" == 10)', '(2 == " 2")',
    '(0 == "")', '(0 == "0")', '("" == 0)', '(1 == "1.0")', '(1.0 == "1")', '(1e2 == "100")',
    '(100 == "1e2")', '("0" == "")', '(0 <= "abc")', '(-1 < "abc")', '(1 < "abc")',
    '("abc" > 0)', '("10" < "9")', '(10 < "9")', '("2" > "10")', '(2 > "10.0")',
    '(1 != "1")', '("1" != 1)', '(0 == "00")', '(1 == "+1")', '(1 == " 1")', '(1 == "1 ")',
    '(-0 == 0)', '("1e2" == 100)', '(1e2 == "1e2")', '(".5" == 0.5)', '(0.5 == ".5")',
    '("nan" == "nan")', '("inf" > "abc")',
]:
    CASES.append(("cmp-literal", "BEGIN { print %s }" % expr))

# --- comparisons with fields (numeric strings)
for expr in [
    '$1 == 10', '$1 == "10"', '$1 < 9', '$1 > 9', '$2 == 10', '$2 == "10.0"', '$3 == 10',
    '$3 == "10x"', '$3 < 10', '$4 == 100', '$5 == 0', '$6 == 0', '$6 == "00"', '$7 == 1',
    '$8 == 0.5', '$9 == 1', '$1 == $2', '$2 == $1', '$6 == $5', '$10 == 0', '$10 == ""',
    '$10 < 0', '$10 >= -1', '($10 == "")', '($10 > 0)',
]:
    CASES.append(("cmp-field", "{ print %s }" % expr))

# --- uninitialized variable, -v assignment, split array numeric string
for expr in ['(u == 0)', '(u == "")', '("" == u)', '(u < 1)', '(u < "1")', '(u > -1)', '(u == "0")']:
    CASES.append(("cmp-uninit", "BEGIN { print %s }" % expr))
for expr in ['(x == 10)', '(x == "10")', '(x < 9)', '(x < "9")', '(x == y)', '(x > y)']:
    CASES.append(("cmp-v", "BEGIN { print %s }" % expr))
CASES.append(("cmp-v", "BEGIN { print (x == 10), (x == \"10\"), (x < 9) }"))
CASES.append(("cmp-split", "BEGIN { n = split(\"10 010 1e1 +10 10x .5\", a, \" \"); print (a[1]==10), (a[2]==10), (a[2]==\"010\"), (a[3]==10), (a[4]==10), (a[5]==10), (a[6]==0.5) }"))
CASES.append(("cmp-arr", "BEGIN { a[1] = \"10\"; b[1] = 10 \"\"; print (a[1] == 10), (b[1] == 10), (a[1] == \"10\") }"))

# --- modulo and int
for expr in ['(-1/1.5) % 3', '(-1) % 3', '(-7) % 3', '7 % (-3)', '(-7) % (-3)', '(-7.5) % 3',
             '(-0.5) % 3', '1.5 % 1', '(-1.5) % 1', '5 % 2.5', '(-5) % 2.5', '1e10 % 7',
             'int(-2.5)', 'int(2.5)', 'int("-2.5")', 'int("abc")', 'int("12abc")', 'int(" 12")']:
    CASES.append(("mod", "BEGIN { printf \"%%.12g|%%d\\n\", (%s), (%s) }" % (expr, expr)))

# --- substr edges
for expr in ['substr("hello", 0, 3)', 'substr("hello", -1, 3)', 'substr("hello", 1, 0)',
             'substr("hello", 2, -1)', 'substr("hello", 6, 2)', 'substr("hello", 2)',
             'substr("hello", 2.7, 2.2)', 'substr("hello", 0)', 'substr("", 1, 2)',
             'substr(12345, 2, 3)', 'substr("hello", 1, 100)', 'substr("hello", -2, 2)']:
    CASES.append(("substr", "BEGIN { print \"[\" %s \"]\" }" % expr))

# --- printf edges
for prog in [
    'printf "[%c][%c][%c]\\n", 65, "B", "BC"',
    'printf "[%c]\\n", 256',
    'printf "[%d][%d][%d]\\n", "3abc", "abc", 3.9',
    'printf "[%d][%d]\\n", -3.9, "-3.9"',
    'printf "[%x][%o][%X]\\n", 255, 8, 255',
    'printf "[%e][%E][%g][%G]\\n", 0, 12345.678, 0.00001234, 100000',
    'printf "[%.0f][%.0f][%.0f]\\n", 0.5, 1.5, 2.5',
    'printf "[%5.2s][%-6.3s]\\n", "abcdef", "abcdef"',
    'printf "[%+d][% d]\\n", 5, 5',
    'printf "[%05d][%-05d]\\n", 42, 42',
    'printf "[%*.*f]\\n", 8, 2, 3.14159',
    'printf "[%i]\\n", 42',
    'printf "[%.3d]\\n", 7',
    'printf "[%u]\\n", 42',
    'printf "%s %s\\n", "10", 10',
    'printf "%d\\n", "0x10"',
    'printf "%d %d\\n", "", 007',
]:
    CASES.append(("printf", "BEGIN { %s }" % prog))

# --- string functions & misc
MISC_BEGIN = [
    'print index("abc", "c"), index("abc", ""), index("", "a")',
    'print length("h\u00e9llo"), length(12345)',
    'print toupper("aBc1"), tolower("AbC1")',
    'x = "aaa"; n = gsub(/a*/, "X", x); print n, x',
    'x = "abc"; n = gsub(/x*/, "-", x); print n, x',
    'x = "abc"; n = sub(/$/, "Z", x); print n, x',
    'x = "abc"; n = gsub(/^/, "Z", x); print n, x',
    'x = "foo bar"; print match(x, /ba./), RSTART, RLENGTH; print match(x, /z/), RSTART, RLENGTH',
    'print ("aba" ~ /a{1,2}b/), ("ab" ~ /a|/), ("" ~ /^$/)',
    'n = split("", a, " "); print n',
    'n = split("a  b", a, " "); print n, a[1], a[2]',
    'n = split("a,,b", a, ","); print n, a[1], a[2], a[3]',
    'n = split("abc", a, ""); print n, a[1], a[2], a[3]',
    'print ("10" + 0), (" 10 " + 0), ("1e2" + 0), (".5" + 0), ("0x10" + 0), ("abc" + 0), ("" + 0)',
    'print (10 ""), (1/3 ""), (0.0000001 ""), (1e20 ""), (123456789012 ""), (-0 "")',
    'print 1/3, 100000, 1000000, 0.1+0.2',
    'print substr("abc", 1, 1) == "a", ("abc" == "abc"), ("abc" < "abd")',
]
for prog in MISC_BEGIN:
    CASES.append(("misc", "BEGIN { %s }" % prog))

MISC_RULE = [
    '$0 = "a b c"; print NF, $2',
    'NF = 2; print "[" $0 "]"',
    '{ $2 = ""; print "[" $0 "]", NF }',
    '$5 = "z"; print "[" $0 "]", NF',
    'print $1, NF; $0 = ""; print NF, "[" $1 "]"',
]
for prog in MISC_RULE:
    CASES.append(("misc-rule", prog if prog.startswith("{") else "{ %s }" % prog))

# --- field splitting
for fs in [" ", "\t", ",", "[:,]", " ", "[ ]", "a"]:
    CASES.append(("fs", "{ print NF, $1, $2, $3 }", DATA, ["-F", fs]))


def main():
    agree_diff = 0
    disagree = []
    for case in CASES:
        label, prog = case[0], case[1]
        data = case[2] if len(case) > 2 else ""
        extra = case[3] if len(case) > 3 else []
        res = {}
        for name, argv in REFS:
            res[name] = run(argv, prog, data, list(extra))
        b = run([BAWK], prog, data, list(extra))
        sigs = set(res.values())
        if len(sigs) == 1:
            ref = next(iter(sigs))
            if ref != b:
                agree_diff += 1
                print("DIFF [%s] prog=%r extra=%r" % (label, prog, extra))
                print("   refs: rc=%s out=%r" % (ref[0], ref[1][:200]))
                print("   bawk: rc=%s out=%r" % (b[0], b[1][:200]))
                for name, v in res.items():
                    if v != ref:
                        print("     (%s differs too: %r)" % (name, v[1][:120]))
        else:
            disagree.append((label, prog, res, b))
    print("\nSUMMARY cases=%d refs-agree-bawk-differs=%d refs-disagree=%d" %
          (len(CASES), agree_diff, len(disagree)))
    if "-v" in sys.argv:
        for label, prog, res, b in disagree:
            print("REFS-DISAGREE [%s] %r" % (label, prog))
            for n, v in res.items():
                print("    %-5s rc=%s out=%r" % (n, v[0], v[1][:140]))
            print("    bawk  rc=%s out=%r" % (b[0], b[1][:140]))


if __name__ == "__main__":
    main()
