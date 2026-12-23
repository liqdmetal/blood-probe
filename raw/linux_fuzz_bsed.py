#!/usr/bin/env python3
"""Random sed-script differential fuzz: bsed vs GNU sed 4.9 (LC_ALL=C), BRE and ERE."""
import random, subprocess, sys, pathlib, tempfile, os

BSED = "/home/a3090/blood-build/tools/bsed"
SED = "/usr/bin/sed"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 5
N = int(sys.argv[2]) if len(sys.argv) > 2 else 500
random.seed(seed)

W = pathlib.Path(tempfile.mkdtemp(prefix="sfuzz-"))
corpus = W / "in.txt"
lines = ["alpha beta gamma", "foo bar baz", "123 456 789", "", "a,b,c", "hello  world", "x*y*z",
         "line with (paren) and [brackets]", "café Straße", "END", "abcabc", "one", "two", "three", "42 17 9"]
corpus.write_text("\n".join(lines) + "\n", encoding="utf-8")
ENV = dict(os.environ, LC_ALL="C")

words = ["alpha", "beta", "gamma", "foo", "bar", "baz", "hello", "world", "abc", "a", "b", "x", "END", "line"]

def rre(ere):
    r = random.random()
    if r < 0.35:
        return random.choice(words)
    if r < 0.5:
        return random.choice(["^" + random.choice(words), random.choice(words) + "$", "^" + random.choice(words) + "$", "."])
    if r < 0.62:
        return random.choice(["[a-z]", "[A-Z]", "[0-9]", "[^0-9]", "[aeiou]", "[[:alpha:]]", "[[:digit:]]", "."])
    if r < 0.75:
        w = random.choice(words[:6])
        q = random.choice(["?", "*", "+"])
        return w + (q if ere else "\\" + q)
    if r < 0.88:
        w1, w2 = random.choice(words), random.choice(words)
        if ere:
            return f"({w1}|{w2})"
        return f"\\({w1}\\|{w2}\\)"
    w = random.choice(words)
    return w + random.choice(["{1,2}", "{2}"]) if ere else w + "\\{" + random.choice(["1,2", "2"]) + "\\}"

def rrepl(groups):
    r = random.random()
    if r < 0.4:
        return random.choice(words).upper() if random.random() < 0.5 else random.choice(words)
    if r < 0.55:
        return "&"
    if r < 0.7:
        return "before-" + random.choice(words) + "-after"
    if r < 0.85 and groups:
        g = random.randint(1, groups)
        return random.choice([f"\\{g}", f"[\\{g}]", f"\\{g}&"])
    return ""

def kommand(ere):
    r = random.random()
    if r < 0.55:
        re_ = rre(ere)
        groups = re_.count("(")
        repl = rrepl(groups)
        flags = random.choice(["", "g", "p", "2", "gi".replace("i", "") or "g"]) if random.random() < 0.3 else random.choice(["", "g"])
        cmd = f"s/{re_}/{repl}/{flags}"
    elif r < 0.68:
        cmd = "p"
    elif r < 0.78:
        cmd = "d"
    elif r < 0.86:
        cmd = "="
    elif r < 0.94:
        a, b = random.sample("abcdefxy", 2)
        cmd = f"y/{a}b/{b}z/"
    else:
        cmd = random.choice(["q", "l 20", "h"])
    addr = ""
    ar = random.random()
    if ar < 0.25:
        addr = str(random.randint(1, 12))
    elif ar < 0.35:
        addr = "$"
    elif ar < 0.50:
        addr = "/" + random.choice(words) + "/"
    elif ar < 0.60:
        addr = f"{random.randint(1,6)},{random.randint(7,14)}"
    elif ar < 0.68:
        addr = "/" + random.choice(words) + "/,/" + random.choice(words) + "/"
    return addr + ("" if not addr else "") + cmd

diffs = []
cases = 0
for i in range(N):
    ere = random.random() < 0.4
    nflag = random.random() < 0.3
    k = random.randint(1, 2)
    script = ";".join(kommand(ere) for _ in range(k))
    flags = (["-n"] if nflag else []) + (["-E"] if ere else [])
    cases += 1
    a = subprocess.run([SED] + flags + [script, str(corpus)], capture_output=True, env=ENV)
    b = subprocess.run([BSED] + flags + [script, str(corpus)], capture_output=True, env=ENV)
    if a.returncode != b.returncode or a.stdout != b.stdout:
        diffs.append((script, flags, a.returncode, a.stdout[:300], b.returncode, b.stdout[:300]))

print(f"seed={seed} scripts={N} diffs={len(diffs)}")
for d in diffs[:25]:
    print("=" * 50)
    print(f"script={d[0]!r} flags={d[1]}")
    print(f"  sed  rc={d[2]} out={d[3]!r}")
    print(f"  bsed rc={d[4]} out={d[5]!r}")
