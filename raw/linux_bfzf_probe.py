#!/usr/bin/env python3
"""bfzf vs fzf 0.76.0 --filter: match-set + exit-code parity over a corpus."""
import random, subprocess, sys

BFZF = "/home/a3090/blood-build/tools/bfzf"
FZF = "/home/a3090/blood-build/ref/fzf/fzf"

random.seed(42)
words = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "iota",
         "kappa", "lambda", "mu", "nu", "xi", "omicron", "pi", "rho", "sigma", "tau"]
lines = []
for i in range(400):
    n = random.randint(1, 3)
    w = random.sample(words, n)
    if random.random() < 0.3:
        w = [x.upper() if random.random() < 0.5 else x for x in w]
    sep = random.choice(["", " ", "/", "-", "_", ".", "\\"])
    lines.append(sep.join(w).encode())
# extra unicode + punctuation lines
lines += [b"Stra\xc3\x9fe", b"caf\xc3\xa9/latte", b"a:b:c::d", b"src/app/main.rs",
          b"foo_bar-baz.txt", b"hello\tworld", b"", b"x"]
data = b"\n".join(lines) + b"\n"


def run(cmd, inp):
    return subprocess.run(cmd, input=inp, capture_output=True)


def query_set(cmd, inp):
    r = run(cmd, inp)
    return r.returncode, set(r.stdout.split(b"\n")) - {b""}


cases = []
qs = ["alp", "a", "ta", "eta", "alpa", "ALPHA", "x", "zzz", "lambda", "lmdb", "abc",
      "a b", "src", "main.rs", "caf", "latte", "stra", "strasse", "STRASSE", "foo_bar",
      "_baz", "hello", "world", "a:b", ":", ".txt", "/", "\\"]
for q in qs:
    cases.append((q, ["-i"]))
for q in ["alpha", "Alpha", "ALPHA", "stra", "Straße", "STR"]:
    cases.append((q, ["+i"]))
for q in ["alp", "ta", "hello", "foo", "main.rs", "caf", "'latte", "latte 'caf", "a 'sp"]:
    cases.append((q, ["-i", "-e"]))

diffs = []
same = 0
for q, flags in cases:
    if "--filter" in FZF:
        pass
    a_cmd = [FZF, "--filter", q] + [f for f in flags if f in ("-i", "+i")] + (["-e"] if "-e" in flags else [])
    b_cmd = [BFZF, "--query", q] + [f for f in flags if f != "-e"] + (["--exact"] if "-e" in flags else [])
    arc, aset = query_set(a_cmd, data)
    brc, bset = query_set(b_cmd, data)
    # fzf exit codes: 0 match, 1 no match
    if arc == brc and aset == bset:
        same += 1
    else:
        only_fzf = sorted(aset - bset)[:5]
        only_bfzf = sorted(bset - aset)[:5]
        diffs.append((q, flags, arc, brc, len(aset), len(bset), only_fzf, only_bfzf))

print(f"bfzf vs fzf: cases={len(cases)} same={same} diff={len(diffs)}")
for d in diffs[:25]:
    print("=" * 50)
    print(f"query={d[0]!r} flags={d[1]} fzf_rc={d[2]} bfzf_rc={d[3]} |fzf|={d[4]} |bfzf|={d[5]}")
    print("  only fzf :", d[6])
    print("  only bfzf:", d[7])

# NUL-separated modes
inp0 = b"\x00".join(lines) + b"\x00"
for q, flags in [("alp", ["-i"]), ("eta", ["-i", "-e"])]:
    r1 = run([FZF, "--filter", q, "--read0", "--print0"] + flags, inp0)
    bflags = [f for f in flags if f != "-e"] + (["--exact"] if "-e" in flags else [])
    r2 = run([BFZF, "--query", q, "--read0", "--print0"] + bflags, inp0)
    s1 = set(r1.stdout.split(b"\x00")) - {b""}
    s2 = set(r2.stdout.split(b"\x00")) - {b""}
    print(f"NUL mode q={q!r} flags={flags}: fzf_rc={r1.returncode} bfzf_rc={r2.returncode} "
          f"set_equal={s1 == s2} |fzf|={len(s1)} |bfzf|={len(s2)}")
    if s1 != s2:
        print("   only fzf :", sorted(s1 - s2)[:5])
        print("   only bfzf:", sorted(s2 - s1)[:5])

# empty query, no-match, --limit
r1 = run([FZF, "--filter", ""], data); r2 = run([BFZF, "--query", ""], data)
print("empty query: fzf rc", r1.returncode, len(set(r1.stdout.split(b"\n")) - {b""}),
      "bfzf rc", r2.returncode, len(set(r2.stdout.split(b"\n")) - {b""}))
r2 = run([BFZF, "--query", "a", "--limit", "5", "-i"], data)
print("bfzf --limit 5 lines:", len(r2.stdout.split(b"\n")) - 1 if r2.stdout.endswith(b"\n") else len(r2.stdout.split(b"\n")))
r2 = run([BFZF, "--query", "a", "--no-sort", "-i"], data)
r1 = run([FZF, "--filter", "a", "-i", "--no-sort"], data)
print("--no-sort set equal:", set(r1.stdout.split(b"\n")) == set(r2.stdout.split(b"\n")))
