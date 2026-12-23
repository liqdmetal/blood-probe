import json, os, subprocess, sys

BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench"
TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BGREP = os.path.join(TOOLS, "bin-bgrep", "bgrep.exe")
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
SRC = os.path.join(BASE, "src")
os.makedirs(os.path.join(BASE, "adv"), exist_ok=True)
ADV = os.path.join(BASE, "adv")

def run(cmd, inp=None, timeout=60):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, input=inp, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

print("=== 1. bgrep vs rg on 5 patterns over src tree (count per file, sorted) ===")
patterns = [
    ("anchor", ["^pub fn "]),
    ("date", ["[0-9]{4}-[0-9]{2}-[0-9]{2}"]),
    ("icase", ["-i", "error"]),
    ("alt", ["foo|bar|baz"]),
    ("unicode", ["café|naïve|λ"]),
]
for name, pargs in patterns:
    rb, ob, eb = run([BGREP, "-c"] + pargs + [SRC])
    rr, orr, er = run([RG, "-c"] + pargs + [SRC])
    nb = sorted(ob.splitlines()); nr = sorted(orr.splitlines())
    same = nb == nr
    print(f"{name:8s} rc={rb}/{rr} lines={len(nb)}/{len(nr)} same={same}")
    if not same:
        sb, sr = set(nb), set(nr)
        print("   only blood:", list(sb - sr)[:3])
        print("   only rg   :", list(sr - sb)[:3])
    if eb.strip() or er.strip():
        print("   stderr blood:", eb[:120], "rg:", er[:120])

print("=== 2. malformed inputs ===")
files = {
    "invalid_utf8.txt": b"ok line\n\xff\xfe bad bytes \x80\x81\nERROR tail\n",
    "longline.txt": b"a" * (10 * 1024 * 1024) + b" needle\n",
    "nul.txt": b"before\x00after needle\n",
    "nonewline.txt": b"no trailing newline needle",
    "crlf.txt": b"one needle\r\ntwo needle\r\n",
}
for fn, data in files.items():
    p = os.path.join(ADV, fn)
    open(p, "wb").write(data)

for fn in files:
    p = os.path.join(ADV, fn)
    rb, ob, eb = run([BGREP, "-c", "needle", p], timeout=30)
    rr, orr, er = run([RG, "-c", "needle", p], timeout=30)
    print(f"{fn:18s} bgrep rc={rb} out={ob.strip()[:40]!r} err={eb.strip()[:80]!r}")
    print(f"{'':18s} rg    rc={rr} out={orr.strip()[:40]!r} err={er.strip()[:80]!r}")

print("=== 3. bjq on malformed NDJSON ===")
jf = os.path.join(ADV, "mixed.ndjson")
open(jf, "w", newline="\n").write('{"a":1}\n{bad json\n{"a":2}\n')
for name, exe in (("bjq", BJQ), ("jq", JQ)):
    rc, o, e = run([exe, "-c", ".a", jf])
    print(name, "rc=", rc, "out=", o[:80], "err=", e[:160])

print("=== 4. bjq vs jq on 5 sample queries (semantic compare, CRLF-insensitive) ===")
nd = os.path.join(BASE, "ndjson15.ndjson")
queries = [
    ("select(.score > 95) | .id", ["-c"]),
    ("select(.active == true) | .name", ["-r"]),
    ("select(.id == 42)", ["-c"]),
    ("{id, score}", ["-c"]),
    ("select(.tags | index(\"alpha\")) | .id", ["-c"]),
]
for q, fl in queries:
    rb, ob, eb = run([BJQ] + fl + [q, nd], timeout=120)
    rr, orr, er = run([JQ] + fl + [q, nd], timeout=300)
    same = ob.replace(b"\r\n", b"\n") == orr.replace(b"\r\n", b"\n")
    print(f"q={q[:44]:44s} bjq rc={rb} bytes={len(ob)} jq rc={rr} bytes={len(orr)} same={same}")
    if not same:
        print("   bjq head:", ob[:120]); print("   jq  head:", orr[:120])
        if rb not in (0,) or eb: print("   bjq err:", eb[:200])
