#!/usr/bin/env python3
"""Random regex differential fuzz: bgrep vs ripgrep 16.0.0 (one file, stdout+rc)."""
import random, subprocess, sys, os, pathlib, tempfile

BGREP = "/home/a3090/blood-build/tools/bgrep"
RG = "/home/a3090/blood-build/ref/rg"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 7
N = int(sys.argv[2]) if len(sys.argv) > 2 else 600
random.seed(seed)

W = pathlib.Path(tempfile.mkdtemp(prefix="rfuzz-"))
corpus = W / "corpus.txt"
lines = []
words = ["alpha", "beta", "Gamma", "delta", "epsilon", "ζήτα", "café", "Straße", "日本語", "Привет",
         "foo_bar", "x1", "42", "3.14", "-7", "a-b", "A.B", "test", "TEST", "mixedCase"]
for i in range(120):
    k = random.randint(1, 6)
    sep = random.choice([" ", "  ", "\t", ", ", "", "/"])
    lines.append(sep.join(random.choice(words) for _ in range(k)))
corpus.write_text("\n".join(lines) + "\n", encoding="utf-8")

LIT = list("abcxyzABCXYZ0123456789 _-./,:;'\"+*=!?#@%&~^")
PROPS = ["L", "Lu", "Ll", "N", "Nd", "P", "S", "Greek", "Han", "Latin", "Cyrillic", "Arabic", "Alphabetic", "Emoji"]


def esc_char(c):
    return "\\" + c if c in "\\^$.|?*+()[]{}" else c


def atom(depth):
    r = random.random()
    if r < 0.30:
        return esc_char(random.choice(LIT))
    if r < 0.38:
        return random.choice([r"\d", r"\D", r"\w", r"\W", r"\s", r"\S"])
    if r < 0.44:
        return random.choice([r"\b", r"\B"])
    if r < 0.52:
        return "."
    if r < 0.62:
        neg = "^" if random.random() < 0.2 else ""
        items = []
        for _ in range(random.randint(1, 3)):
            t = random.random()
            if t < 0.45:
                a, b = sorted(random.sample("abcdefxyz0123", 2))
                items.append(f"{a}-{b}")
            elif t < 0.6:
                items.append(random.choice([r"\d", r"\s", r"\w", r"\p{Greek}", r"\p{Lu}"]))
            else:
                items.append(esc_char(random.choice("abcxyz0123_- .") if random.random() < 0.8 else random.choice("^]\\-")))
        return "[" + neg + "".join(items) + "]"
    if r < 0.70:
        return r"\p{" + random.choice(PROPS) + "}"
    if depth >= 3:
        return esc_char(random.choice("abc123"))
    if r < 0.86:
        return "(" + gen(depth + 1) + ")"
    if r < 0.93:
        return "(?:" + gen(depth + 1) + ")"
    return "(?i:" + gen(depth + 1) + ")"


def quantified(depth):
    a = atom(depth)
    r = random.random()
    if r < 0.55:
        return a
    q = random.choice(["?", "*", "+", "{2}", "{1,3}", "{0,2}", "{2,}"])
    if random.random() < 0.15:
        q += "?"
    return a + q


def gen(depth=0):
    parts = []
    for _ in range(random.randint(1, 3)):
        parts.append(quantified(depth))
    s = "".join(parts)
    if depth < 2 and random.random() < 0.3:
        s = s + "|" + "".join(quantified(depth) for _ in range(random.randint(1, 2)))
    if depth == 0:
        if random.random() < 0.15:
            s = "^" + s
        if random.random() < 0.15:
            s = s + "$"
    return s


FLAGSETS = [[], ["-i"], ["-o"], ["-c"], ["-w"], ["-x"], ["-v"], ["-o", "-i"], ["-c", "-w"], ["-n"], ["-b"], ["-o", "-w"], ["-o", "-x"], ["-U"], ["-U", "--multiline-dotall"], ["--no-unicode"], ["-S"], ["-o", "-U"], ["-c", "--no-unicode"], ["-i", "--no-unicode"], ["-S", "-o"]]

diffs = []
cases = 0
bad_re = 0
for p in range(N):
    pat = gen()
    for fl in FLAGSETS:
        cases += 1
        a = subprocess.run([RG, "--no-config", "--color", "never"] + fl + ["--", pat, str(corpus)], capture_output=True)
        b = subprocess.run([BGREP, "--no-config", "--color", "never"] + fl + ["--", pat, str(corpus)], capture_output=True)
        if a.returncode not in (0, 1):
            bad_re += 1
        if a.returncode != b.returncode or a.stdout != b.stdout:
            diffs.append((pat, fl, a.returncode, a.stdout[:200], b.returncode, b.stdout[:200]))

print(f"seed={seed} patterns={N} cases={cases} ref_invalid_regex={bad_re} diffs={len(diffs)}")
for d in diffs[:25]:
    print("=" * 50)
    print(f"pattern={d[0]!r} flags={d[1]}")
    print(f"  rg    rc={d[2]} out={d[3]!r}")
    print(f"  bgrep rc={d[4]} out={d[5]!r}")
