#!/usr/bin/env python3
"""Random sort option/key differential fuzz: bsort vs GNU coreutils sort 9.5 (LC_ALL=C)."""
import random, subprocess, sys, pathlib, tempfile, os

BSORT = "/home/a3090/blood-build/tools/bsort"
SORT = "/usr/bin/sort"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 11
N = int(sys.argv[2]) if len(sys.argv) > 2 else 500
random.seed(seed)

W = pathlib.Path(tempfile.mkdtemp(prefix="sortfuzz-"))
ENV = dict(os.environ, LC_ALL="C")

field_pool = ["alpha", "Beta", "gamma", "ALPHA", "beta", "10", "2", "100", "-5", "+3.5", "3.14", "1e2",
              "1K", "2M", "500", "1.5G", "Jan", "Dec", "feb", "MAR", "v1.2", "v1.10", "1.2.3", "1.10.0",
              "", " ", "  ", "a b", "x\ty", "foo,bar", "foo,10", "foo,2", "abc123", "abc45", "zz", "Zz"]


def gen_data(nlines):
    lines = []
    nf = random.randint(2, 4)
    sep = random.choice([" ", "\t", ",", ":"])
    for _ in range(nlines):
        fields = []
        for _ in range(nf):
            fields.append(random.choice(field_pool))
        lines.append(sep.join(fields))
    return sep, lines


FLAGS = ["-n", "-r", "-u", "-f", "-b", "-g", "-h", "-V", "-M", "-s", "-d", "-i"]
MODS = ["", "n", "r", "f", "b", "V", "h", "g"]


def gen_opts(sep, nfields):
    args = []
    used = set()
    # key(s)
    for _ in range(random.randint(0, 2)):
        kf = random.randint(1, nfields)
        if random.random() < 0.5:
            kdef = str(kf)
        else:
            ke = random.randint(kf, nfields)
            kdef = f"{kf},{ke}"
        if random.random() < 0.5:
            m1 = random.choice(MODS)
            if m1:
                kdef = kdef + m1
        if random.random() < 0.3:
            m2 = random.choice(MODS)
            if m2:
                kdef = kdef + m2
        args += ["-k", kdef]
    if random.random() < 0.6:
        args += ["-t", sep]
    pool = FLAGS if not args else [f for f in FLAGS if f not in ("-n", "-g", "-h", "-V", "-M", "-d", "-i")]
    for f in random.sample(pool, random.randint(0, 3)):
        if f not in used:
            args.append(f); used.add(f)
    if random.random() < 0.08:
        args.append("-c")
    return args


diffs = []
for i in range(N):
    sep, lines = gen_data(random.randint(3, 25))
    data = ("\n".join(lines) + "\n").encode()
    f = W / "data.txt"
    f.write_bytes(data)
    nf = max(l.count(sep) for l in lines) + 1 if lines else 1
    args = gen_opts(sep, nf)
    a = subprocess.run([SORT] + args + [str(f)], capture_output=True, env=ENV)
    b = subprocess.run([BSORT] + args + [str(f)], capture_output=True, env=ENV)
    if a.returncode != b.returncode or a.stdout != b.stdout:
        diffs.append((args, data[:400], a.returncode, a.stdout[:400], b.returncode, b.stdout[:400]))

print(f"seed={seed} runs={N} diffs={len(diffs)}")
for d in diffs[:20]:
    print("=" * 50)
    print(f"args={d[0]}")
    print(f"  data={d[1]!r}")
    print(f"  sort  rc={d[2]} out={d[3]!r}")
    print(f"  bsort rc={d[4]} out={d[5]!r}")
