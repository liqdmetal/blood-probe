import json, os, random, subprocess, sys

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\fuzz"
os.makedirs(BASE, exist_ok=True)

rng = random.Random(20261223)
ALPH = ["a", "b", "c", "1", "2", " ", "_", "é", "E", "\\n"]
PAT_ATOMS = ["a", "b", "c", "1", "[ab]", "[^a]", "[a-c]", "[0-9]", ".", "\\d", "\\w", "\\s", "\\p{L}", "é", "A"]
QT = ["", "", "", "*", "+", "?", "*?", "+?", "??", "{1,2}", "{0,3}", "{2}"]

def pat(depth=0):
    r = rng.random()
    if depth > 2 or r < 0.35:
        a = rng.choice(PAT_ATOMS)
        return a + rng.choice(QT)
    if r < 0.55:
        return pat(depth+1) + pat(depth+1)
    if r < 0.7:
        return "(" + pat(depth+1) + ")"
    if r < 0.8:
        return "(" + pat(depth+1) + "|" + rng.choice(["", pat(depth+1)]) + ")"
    if r < 0.9:
        return rng.choice(["^", "\\b", "\\B"]) + pat(depth+1)
    return pat(depth+1) + rng.choice(["$", "\\b"])

def rand_str():
    n = rng.randint(0, 8)
    return "".join(rng.choice(ALPH) for _ in range(n))

cases = []
for i in range(600):
    p = pat()
    # skip constructs jq rejects in this grammar (double quantifier etc.)
    if any(x in p for x in ["**", "++", "??+"]):
        continue
    flags = rng.choice(["", "", "g", "i", "m", "s", "ig", "gm", "gms"])
    cases.append({"re": p, "f": flags, "s": rand_str()})

doc = json.dumps(cases)
PROG = r'''
.[] as $c | [$c.re, $c.f,
  ($c.s | try test($c.re; $c.f) catch "ERR"),
  ($c.s | try [match($c.re; $c.f) | [.offset, .length, .string, (.captures | map(.string))]] catch "ERR"),
  ($c.s | try gsub($c.re; "X"; $c.f) catch "ERR"),
  ($c.s | try [scan($c.re; $c.f)] catch "ERR"),
  ($c.s | try [splits($c.re; $c.f)] catch "ERR")
]
'''
open(os.path.join(BASE, "cases.json"), "w", encoding="utf-8", newline="\n").write(doc)
open(os.path.join(BASE, "prog.jq"), "w", encoding="utf-8", newline="\n").write(PROG)

def run(exe):
    p = subprocess.run([exe, "-c", "-f", os.path.join(BASE, "prog.jq"), os.path.join(BASE, "cases.json")],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    return p.returncode, p.stdout.replace(b"\r\n", b"\n").decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

rb, ob, eb = run(BJQ)
rr, orr, er = run(JQ)
print("bjq rc", rb, "err", eb[:300])
print("jq  rc", rr, "err", er[:300])
lb = ob.splitlines(); lr = orr.splitlines()
print("lines", len(lb), len(lr))
mis = []
for i, (a, b) in enumerate(zip(lb, lr)):
    if a != b:
        mis.append((i, a, b))
print("mismatch lines:", len(mis), "of", min(len(lb), len(lr)))
seen = set()
for i, a, b in mis[:40]:
    c = cases[i]
    key = (c["re"], c["f"])
    print("CASE", json.dumps(c, ensure_ascii=False))
    print("  bjq:", a[:300])
    print("  jq :", b[:300])
json.dump([{"i": i, "case": cases[i], "bjq": a, "jq": b} for i, a, b in mis], open(os.path.join(BASE, "mismatches.json"), "w"), ensure_ascii=False, indent=1)
