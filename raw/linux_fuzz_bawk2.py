#!/usr/bin/env python3
"""Random POSIX-awk program differential fuzz: bawk2 0.2.0 vs independent awks.

References: gawk 5.3.0 (default mode), goawk 1.34.0, busybox awk 1.35.0.
(gawk --posix is NOT used: it compares numeric-looking strings numerically even
for two string constants, disagreeing with gawk default, goawk, busybox and
bawk2 alike.)

Generates deterministic POSIX programs (no rand/srand/getline/system/for-in
order/time functions/redirection). A case is reported as a CANDIDATE only when
the three references agree with each other and bawk2 differs; cases where the
references disagree are counted as AMBIG.
Usage: linux_fuzz_bawk2.py <seed> <n_programs>
"""
import random
import subprocess
import sys

BAWK = "/home/a3090/blood-build/tools/bawk2"
REFS = [
    ("gawk", ["/usr/bin/gawk"]),
    ("goawk", ["/home/a3090/blood-build/ref/goawk"]),
    ("busybox", ["/home/a3090/blood-build/ref/busybox", "awk"]),
]
PROG = "/tmp/bawk_fuzz_prog.awk"
INP = "/tmp/bawk_fuzz_data.txt"

DATA = (
    "10 20 30\n"
    "foo bar baz\n"
    " 1  2 \n"
    "\n"
    "x,y,z\n"
    "0 1 007\n"
    "hello world\n"
    "3.5 -2 1e3\n"
    "a b\n"
)

VARS = ["x", "y", "z", "n", "s", "t"]
NUMS = ["0", "1", "2", "3", "5", "10", "0.5", "1.5", "2.5", "100", "1e2", "007", "-1", "3.25"]
STRS = ['"a"', '"abc"', '"10"', '""', '"foo"', '"bar"', '" "', '","', '"0"', '"1"', '"xyz"', '"a b"']
FIELDS = ["$0", "$1", "$2", "$3", "$NF", "$(1+1)", "$(NF-1)", "NF", "NR", "FNR"]
RES = ["a", "b", "o", ".", "[a-z]", "[^0-9]", "^f", "o$", "a|b", "ab*", "a+", "x?y", "[0-9]{2}",
       "(ab|cd)", "[[:digit:]]", "[[:alpha:]]+", "\\.", "1|2|3", "[0-7]+", "^$", "[ \t]+", "w|[0-9]"]


def atom(rng, depth):
    r = rng.random()
    if r < 0.22:
        return rng.choice(NUMS)
    if r < 0.42:
        return rng.choice(STRS)
    if r < 0.62:
        return rng.choice(FIELDS)
    if r < 0.72:
        return rng.choice(VARS)
    if r < 0.80:
        return "length(%s)" % rng.choice(FIELDS + STRS)
    if r < 0.86:
        return "toupper(%s)" % rng.choice(STRS + ["$1", "$2"])
    if r < 0.90:
        return "tolower(%s)" % rng.choice(STRS + ["$1"])
    if r < 0.94:
        return "int(%s)" % num_expr(rng, depth + 1)
    if r < 0.97:
        return "substr(%s, %s)" % (rng.choice(STRS + ["$0", "$1"]), rng.choice(["1", "2", "3", "0"]))
    return "length()"


def num_expr(rng, depth=0):
    if depth > 2:
        return rng.choice(NUMS + ["$1", "NF"])
    r = rng.random()
    if r < 0.35:
        return atom(rng, depth)
    if r < 0.70:
        return "(%s %s %s)" % (num_expr(rng, depth + 1), rng.choice(["+", "-", "*"]), num_expr(rng, depth + 1))
    if r < 0.82:
        return "(%s / %s)" % (num_expr(rng, depth + 1), rng.choice(["2", "3", "1.5", "4", "10"]))
    if r < 0.90:
        return "(%s %% %s)" % (num_expr(rng, depth + 1), rng.choice(["2", "3", "5", "4"]))
    if r < 0.96:
        return "(%s ^ %s)" % (rng.choice(["2", "3", "1.5", "10"]), rng.choice(["1", "2", "3", "0"]))
    return "-%s" % num_expr(rng, depth + 1)


def str_expr(rng, depth=0):
    if depth > 2:
        return rng.choice(STRS + FIELDS)
    r = rng.random()
    if r < 0.4:
        return atom(rng, depth)
    if r < 0.7:
        return "(%s %s)" % (str_expr(rng, depth + 1), str_expr(rng, depth + 1))
    if r < 0.85:
        return "substr(%s, %s, %s)" % (str_expr(rng, depth + 1), rng.choice(["1", "2", "3", "0"]),
                                       rng.choice(["1", "2", "3", "10"]))
    if r < 0.93:
        return "toupper(%s)" % str_expr(rng, depth + 1)
    return "sprintf(%s, %s)" % (rng.choice(['"%s|%d"', '"%5.2f"', '"%x"', '"%c"']),
                                rng.choice([str_expr(rng, depth + 1), num_expr(rng, depth + 1)]))


def gen_ere(rng):
    r = rng.random()
    if r < 0.25:
        return rng.choice(RES)
    if r < 0.5:
        return rng.choice(ATOMS) + rng.choice(ATOMS)
    if r < 0.65:
        return rng.choice(ATOMS) + "|" + rng.choice(ATOMS + RES[:8])
    if r < 0.8:
        return "(" + rng.choice(ATOMS) + rng.choice(ATOMS) + ")" + rng.choice(["*", "+", "?", "{1,2}", "{2}", ""])
    if r < 0.9:
        return rng.choice(ATOMS) + rng.choice(["*", "+", "?", "{1,2}"]) + rng.choice(ATOMS)
    return rng.choice(ANCHORED)


ANCHORED = ["^f", "o$", "^$", "^a", "b$", "^[0-9]", "[0-9]$", "^.", ".$"]
ATOMS = ["a", "b", "o", "f", "w", "[a-z]", "[^0-9]", "[[:digit:]]", "[[:alpha:]]", "[ \\t]", "\\.", ".", "1", "2", "3", "x"]


def cond_expr(rng, depth=0):
    if depth > 2:
        return "(%s %s %s)" % (num_expr(rng, depth + 1), rng.choice(["<", "<=", ">", ">=", "==", "!="]),
                               str_expr(rng, depth + 1))
    r = rng.random()
    if r < 0.15:
        return "(%s ~ /%s/)" % (str_expr(rng, depth + 1), gen_ere(rng))
    if r < 0.25:
        return "(%s !~ /%s/)" % (str_expr(rng, depth + 1), gen_ere(rng))
    if r < 0.55:
        left = atom(rng, depth) if rng.random() < 0.7 else str_expr(rng, 2)
        right = atom(rng, depth) if rng.random() < 0.7 else num_expr(rng, depth + 1)
        return "(%s %s %s)" % (left, rng.choice(["<", "<=", ">", ">=", "==", "!="]), right)
    if r < 0.75:
        return "(%s && %s)" % (cond_expr(rng, depth + 1), cond_expr(rng, depth + 1))
    if r < 0.9:
        return "(%s || %s)" % (cond_expr(rng, depth + 1), cond_expr(rng, depth + 1))
    return "(!%s)" % cond_expr(rng, depth + 1)


def any_expr(rng, depth=0):
    r = rng.random()
    if r < 0.45:
        return num_expr(rng, depth)
    if r < 0.8:
        return str_expr(rng, depth)
    return cond_expr(rng, depth + 1)


def stmt(rng, depth=0):
    r = rng.random()
    if depth < 2 and r < 0.2:
        v = rng.choice(VARS)
        if rng.random() < 0.5:
            return "%s = %s" % (v, any_expr(rng, 1))
        return "%s %s %s" % (v, rng.choice(["+=", "-=", "*="]), rng.choice(["1", "2", "3", "$1"]))
    if depth < 2 and r < 0.28:
        return "%s = %s" % (rng.choice(["$1", "$2", "$3"]), str_expr(rng, 1))
    if r < 0.42:
        return "print %s" % " ".join(any_expr(rng, 1) for _ in range(rng.randint(1, 3)))
    if r < 0.46:
        return "print"
    if r < 0.60:
        fmt = rng.choice(['"%s"', '"<%s>"', '"%d"', '"%i|%s"', '"%5d|"', '"%-5d|"', '"%.2f"', '"%.3g"',
                          '"%x"', '"%X"', '"%o"', '"%e"', '"%c"', '"%s\\n"', '"%d %d"', '"%*d"', '"%%|%s"',
                          '"%10.3f"', '"%+d"', '"% d"'])
        if "%*d" in fmt:
            args = ["(%s)" % rng.choice(["2", "3"]), num_expr(rng, 1)]
        else:
            cnt = fmt.count("%") - fmt.count("%%")
            args = [any_expr(rng, 1) for _ in range(cnt)]
        return ("printf %s, %s" % (fmt, ", ".join(args))) if args else ("printf %s" % fmt)
    if depth < 2 and r < 0.70:
        return "if (%s) { %s } else { %s }" % (cond_expr(rng, 1), stmt(rng, depth + 1), stmt(rng, depth + 1))
    if depth < 2 and r < 0.78:
        return "while (i++ < %d) { %s }" % (rng.randint(1, 3), rng.choice(["print i", "print i, $1", "x += i"]))
    if r < 0.85:
        v = rng.choice(["x", "y", "s", "$1", "$0"])
        return "%s(/%s/, %s, %s); print %s" % (rng.choice(["sub", "gsub"]), gen_ere(rng),
                                               rng.choice(['"Z"', '"&"', '"<&>"', '""', '"&&"']), v, v)
    if r < 0.91:
        return "print match(%s, /%s/), RSTART, RLENGTH" % (str_expr(rng, 1), gen_ere(rng))
    if r < 0.96:
        return 'n = split(%s, arr, %s); print n, arr[1], arr[2]' % (
            str_expr(rng, 1), rng.choice(['","', '" "', '""', '"[0-9]"', '"[[:space:]]+"']))
    return 'print sprintf(%s, %s)' % (rng.choice(['"%s|%d"', '"%5.2f"', '"%x"', '"%c"']),
                                      rng.choice([str_expr(rng, 2), num_expr(rng, 2)]))


def program(rng):
    parts = []
    if rng.random() < 0.5:
        parts.append("BEGIN { %s }" % "; ".join(stmt(rng, 1) for _ in range(rng.randint(1, 2))))
    pat = rng.random()
    body = "; ".join(stmt(rng) for _ in range(rng.randint(1, 3)))
    if pat < 0.25:
        parts.append("{ %s }" % body)
    elif pat < 0.45:
        parts.append("/%s/ { %s }" % (gen_ere(rng), body))
    elif pat < 0.6:
        parts.append("%s { %s }" % (cond_expr(rng, 1), body))
    elif pat < 0.75:
        parts.append("NR == %d, NR == %d { %s }" % (rng.randint(1, 3), rng.randint(4, 7), body))
    elif pat < 0.85:
        parts.append("$%d ~ /%s/ { %s }" % (rng.randint(1, 3), gen_ere(rng), body))
    else:
        parts.append("{ %s }" % body)
        parts.append("END { %s }" % stmt(rng, 1))
    if rng.random() < 0.25:
        parts.append("END { print NR, NF, $0 }")
    return "\n".join(parts)


def run(argv, extra):
    args = argv + extra + ["-f", PROG, INP]
    try:
        p = subprocess.run(args, capture_output=True, timeout=5)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""


def main():
    seed = int(sys.argv[1])
    n = int(sys.argv[2])
    with open(INP, "w") as f:
        f.write(DATA)
    rng = random.Random(seed)
    diffs = ambig = timeouts = nonposix_ref = tested = 0
    for i in range(n):
        prog = program(rng)
        with open(PROG, "w") as f:
            f.write(prog + "\n")
        extra = []
        rr = rng.random()
        if rr < 0.12:
            extra = ["-F", ","]
        elif rr < 0.2:
            extra = ["-F", "\t"]
        elif rr < 0.28:
            extra = ["-v", "FS=,"]
        elif rr < 0.34:
            extra = ["-v", "OFS=|"]
        ref_out = {}
        for name, argv in REFS:
            rc, out, err = run(argv, extra)
            ref_out[name] = (rc, out, err)
        bc, bo, be = run([BAWK], extra)
        tested += 1
        if any(v[0] == "TIMEOUT" for v in ref_out.values()) or bc == "TIMEOUT":
            timeouts += 1
            continue
        # refs agree among themselves?
        rsig = set((v[0], v[1]) for v in ref_out.values())
        if len(rsig) > 1:
            # references disagree with each other: check if bawk2 differs from all of them -> ambig noise
            ambig += 1
            if ambig <= 5:
                print("[REFS-DISAGREE i=%d] prog=%r extra=%r" % (i, prog, extra))
                for nm, v in ref_out.items():
                    print("   %-8s rc=%s out=%r" % (nm, v[0], v[1][:160]))
                print("   bawk2    rc=%s out=%r" % (bc, bo[:160]))
            continue
        rrc, rout = next(iter(rsig))
        if (bc, bo) == (rrc, rout):
            continue
        # both error with empty stdout -> count separately
        if rrc != 0 and bc != 0 and rout == b"" and bo == b"":
            nonposix_ref += 1
            continue
        diffs += 1
        if diffs <= 30:
            print("=" * 70)
            print("[CANDIDATE %d] seed=%d i=%d extra=%r" % (diffs, seed, i, extra))
            print("prog: %r" % prog)
            print("refs : rc=%s out=%r" % (rrc, rout[:400]))
            for nm, v in ref_out.items():
                print("   %-8s rc=%s err=%r" % (nm, v[0], v[2][:120]))
            print("bawk2: rc=%s out=%r err=%r" % (bc, bo[:400], be[:200]))
    print("SUMMARY seed=%d programs=%d candidates=%d refs-disagree=%d both-error=%d timeouts=%d" %
          (seed, tested, diffs, ambig, nonposix_ref, timeouts))


if __name__ == "__main__":
    main()
