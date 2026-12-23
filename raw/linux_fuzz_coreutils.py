"""Randomised differential: bfd/fd, bdiff/diff, bwc/wc, bhash/sha256sum, bdu/du.
Usage: linux_fuzz_coreutils.py TOOLS_DIR FD_BIN SEED SECONDS_PER_SUITE"""
import os, random, shutil, subprocess, sys, tempfile, time
T, FD, SEED, SECS = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
R = random.Random(SEED)
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": "/nonexistent"}

def run(cmd, cwd=None, inp=None):
    p = subprocess.run(cmd, cwd=cwd, input=inp, capture_output=True, env=ENV, timeout=20)
    return p.returncode, p.stdout, p.stderr

def report(suite, n, diffs):
    print(f"## {suite}: cases={n} diffs={len(diffs)}")
    for d in sorted(diffs, key=lambda d: len(repr(d)))[:7]:
        print("  ", *[repr(x)[:300] for x in d], sep="\n   ")

def loop(suite, case):
    n, diffs, end = 0, [], time.time() + SECS
    while time.time() < end:
        n += 1
        d = case()
        if d:
            diffs.append(d)
    report(suite, n, diffs)

NAMES = ["a", "b.txt", "C.TXT", "d.tar.gz", ".hid", "foo bar", "x-1", "\u00e9.md", "Makefile", "z.rs", "node", "[b]", "n\\q"]

def tree(root, depth=0):
    for name in R.sample(NAMES, R.randint(1, 6)):
        p = os.path.join(root, name)
        k = R.random()
        if k < .35 and depth < 3:
            os.mkdir(p); tree(p, depth + 1)
        elif k < .42:
            os.symlink(R.choice(NAMES), p)
        else:
            with open(p, "wb") as f:
                f.write(b"x" * R.choice([0, 0, 1, 10, 999, 1000, 1024, 5000]))
            if R.random() < .15:
                os.chmod(p, 0o755)
    if R.random() < .35:
        with open(os.path.join(root, R.choice([".gitignore", ".ignore", ".fdignore"])), "w") as f:
            f.write("\n".join(R.choice(["*.txt", "/a", "node/", "!b.txt", "**/z.rs", "x-*", "d.*", "foo bar", "a/**", "#c", "\\[b\\]", "[a-c]*", "!node", "*/a"]) for _ in range(R.randint(1, 3))) + "\n")

work = tempfile.mkdtemp(prefix="cufuzz")
state = {"i": 0, "root": None}

def fd_case():
    if state["i"] % 40 == 0:
        if state["root"]:
            shutil.rmtree(state["root"])
        state["root"] = os.path.join(work, f"t{state['i']}")
        os.makedirs(os.path.join(state["root"], ".git"))
        tree(state["root"])
    state["i"] += 1
    args = []
    for flag in (["-H"], ["-I"], ["-L"], ["-s"], ["-i"], ["-p"], ["-a"], ["-0"], ["-u"], ["--no-ignore-vcs"], ["--no-ignore-parent"], ["--strip-cwd-prefix"]):
        if R.random() < .12:
            args += flag
    if R.random() < .3: args += ["-t", R.choice("fdlxe")]
    if R.random() < .2: args += ["-d", str(R.randint(1, 4))]
    if R.random() < .1: args += ["--min-depth", str(R.randint(1, 3))]
    if R.random() < .1: args += ["--exact-depth", str(R.randint(1, 3))]
    if R.random() < .2: args += ["-e", R.choice(["txt", "TXT", "gz", "tar.gz", ".md", "rs"])]
    if R.random() < .15: args += ["-E", R.choice(["*.txt", "a", "node", "/b.txt", "foo*", "**/a"])]
    if R.random() < .15: args += ["-S", R.choice(["+1k", "-1k", "+1ki", "-10b", "1000b", "+0b"])]
    if R.random() < .15: args += ["--prune"]
    mode = R.random()
    if mode < .25: args += ["-g", R.choice(["*.txt", "[a-c]*", "*", "{a,b.txt}", "**/a", "?", "*.{md,rs}", "[!a]*"])]
    elif mode < .4: args += ["-F", R.choice([".", "a", "o b", "[b]", "TXT"])]
    elif mode < .8: args += [R.choice(["a", "^a$", "\\.txt$", "T", "^\\.", "o+", "[A-Z]", "e|x", "\u00e9", "."])]
    a = run([FD, "--color", "never"] + args, state["root"])
    b = run([f"{T}/bfd", "--color", "never"] + args, state["root"])
    sep = b"\0" if "-0" in args else b"\n"
    if b"leading dot" in a[2]:  # fd refuses these patterns outright
        return
    if (a[0] == 0) != (b[0] == 0) or sorted(a[1].split(sep)) != sorted(b[1].split(sep)):
        return args, state["root"], a[0], b[0], sorted(set(a[1].split(sep)) - set(b[1].split(sep)))[:4], sorted(set(b[1].split(sep)) - set(a[1].split(sep)))[:4], a[2][:150], b[2][:150]

def text():
    ls = [R.choice([b"a", b"b", b"c", b"", b" a", b"a ", b"\ta", b"A", b"foo(){", b"}", b"x\xc3\xa9", b"int f()", b"a  b", b"a b"]) for _ in range(R.randint(0, 14))]
    s = b"\n".join(ls)
    return s + b"\n" if ls and R.random() < .8 else s

def mutate(s):
    ls = s.split(b"\n")
    for _ in range(R.randint(0, 4)):
        k, i = R.random(), R.randint(0, len(ls))
        if k < .4: ls.insert(i, R.choice([b"a", b"NEW", b"", b"b "]))
        elif k < .7 and i < len(ls): ls.pop(i)
        elif i < len(ls): ls[i] = R.choice([b"chg", ls[i] + b" ", ls[i].upper(), ls[i].replace(b" ", b"  ")])
    return b"\n".join(ls)

def diff_case():
    a = text(); b = mutate(a) if R.random() < .8 else text()
    d = os.path.join(work, "d"); os.makedirs(d, exist_ok=True)
    open(d + "/f1", "wb").write(a); open(d + "/f2", "wb").write(b)
    for f in ("f1", "f2"): os.utime(d + "/" + f, (1700000000, 1700000000))
    args = list(R.choice([[], ["-u"], ["-U0"], ["-U1"], ["-c"], ["-C1"], ["-e"], ["-n"], ["-q"], ["-s"], ["-y"], ["-y", "-W", "40"]]))
    for f in ("-i", "-w", "-b", "-B", "-Z", "-t", "-T", "-a", "-d"):
        if R.random() < .08: args.append(f)
    x = run(["diff"] + args + ["f1", "f2"], d)
    y = run([f"{T}/bdiff"] + args + ["f1", "f2"], d)
    if x[:2] != y[:2]:
        return args, a, b, x[0], y[0], x[1], y[1], y[2][:120]

def wc_case():
    s = b"".join(R.choice([b"a", b" ", b"\n", b"\t", b"\r", b"\x0b", b"\x0c", b"\0", b"\xc3\xa9", b"\xff", b"\xc2\xa0", b"\xe2\x80\x83", b"\xe4\xb8\xad", b"\xf0\x9f\x98\x80", b"\x01"]) for _ in range(R.choice([0, 3, 20, 200, 70000 if R.random() < .1 else 50])))
    args = [f for f in ("-l", "-w", "-c", "-m", "-L") if R.random() < .4]
    e = dict(ENV, LC_ALL=R.choice(["C", "C.UTF-8"]))
    x = subprocess.run(["wc"] + args, input=s, capture_output=True, env=e)
    y = subprocess.run([f"{T}/bwc"] + args, input=s, capture_output=True, env=e)
    if (x.returncode, x.stdout.split()) != (y.returncode, y.stdout.split()):
        return e["LC_ALL"], args, s, x.stdout, y.stdout, y.stderr[:120]

import hashlib
def hash_case():
    n = R.choice([0, 1, 55, 56, 63, 64, 65, 1023, 1024, 1025, 2048, 2049, 16384, 65535, 65536, 65537, R.randint(0, 300000)])
    s = R.randbytes(n)
    x = hashlib.sha256(s).hexdigest().encode()
    y = run([f"{T}/bhash", "-a", "sha256"], inp=s)
    if not y[1].startswith(x): return n, x, y

def du_case():
    root = os.path.join(work, "du")
    shutil.rmtree(root, ignore_errors=True); os.makedirs(root); tree(root)
    args = R.choice([["-s", "-b"], ["-s", "-k"], ["-s", "--inodes"], ["-s", "-L", "-b"]])
    x = run(["du"] + args + ["."], root); y = run([f"{T}/bdu"] + args + ["."], root)
    if x[1].split()[:1] != y[1].split()[:1]: return args, x, y

for name, c in (("bfd", fd_case), ("bdiff", diff_case), ("bwc", wc_case), ("bhash", hash_case), ("bdu", du_case)):
    loop(name, c)
shutil.rmtree(work)
