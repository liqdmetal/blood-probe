import json, os, random, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\fuzz"
os.makedirs(BASE, exist_ok=True)

# Part 1: classify the 600-case mismatches: do test/match (non-global) ever differ?
mis = json.load(open(os.path.join(BASE, "mismatches.json")))
other = []
for m in mis:
    try:
        b = json.loads(m["bjq"]); j = json.loads(m["jq"])
    except Exception:
        other.append(("unparsed", m)); continue
    t_same = b[2] == j[2]; m_same = b[3] == j[3]
    if not (t_same and m_same):
        other.append(("test/match differ", m))
print("total mismatches", len(mis), "non-empty-class candidates", len(other))
for kind, m in other[:20]:
    print(kind, json.dumps(m["case"], ensure_ascii=False))
    print("  bjq:", m["bjq"][:260])
    print("  jq :", m["jq"][:260])

# Part 2: non-global fuzz (no gsub/scan/splits), flags without g
rng = random.Random(777)
ALPH = ["a", "b", "c", "1", "2", " ", "_", "é", "E", "\n"]
PAT_ATOMS = ["a", "b", "c", "ab", "[ab]", "[^a]", "[a-c]", "[0-9]", ".", "\\d", "\\w", "\\s", "\\p{L}", "é", "A", "\\b", "\\B", "^", "$"]
QT = ["", "", "", "*", "+", "?", "*?", "+?", "??", "{1,2}", "{0,3}", "{2}"]

def pat(depth=0):
    r = rng.random()
    if depth > 2 or r < 0.3:
        a = rng.choice(PAT_ATOMS)
        if a in ("^", "$", "\\b", "\\B"):
            return a + (rng.choice(PAT_ATOMS) if rng.random() < 0.6 else "")
        return a + rng.choice(QT)
    if r < 0.5:
        return pat(depth+1) + pat(depth+1)
    if r < 0.62:
        return "(" + pat(depth+1) + ")"
    if r < 0.8:
        return "(" + pat(depth+1) + "|" + pat(depth+1) + ")"
    if r < 0.9:
        return "(?:" + pat(depth+1) + ")"
    return pat(depth+1) + rng.choice(["$", "\\b"])

def rand_str():
    return "".join(rng.choice(ALPH) for _ in range(rng.randint(0, 9)))

cases = []
while len(cases) < 700:
    p = pat()
    if any(x in p for x in ["**", "++", "??+", "++?", "**?"]):
        continue
    cases.append({"re": p, "f": rng.choice(["", "", "i", "m", "s", "ims"]), "s": rand_str()})

doc = json.dumps(cases)
PROG = r'''
.[] as $c | [$c.re, $c.f,
  ($c.s | try test($c.re; $c.f) catch "ERR"),
  ($c.s | try [match($c.re; $c.f) | [.offset, .length, .string, (.captures | map(.string))]] catch "ERR"),
  ($c.s | try capture($c.re; $c.f) catch "ERR"),
  ($c.s | try sub($c.re; "X"; $c.f) catch "ERR")
]
'''
open(os.path.join(BASE, "cases2.json"), "w", encoding="utf-8", newline="\n").write(doc)
open(os.path.join(BASE, "prog2.jq"), "w", encoding="utf-8", newline="\n").write(PROG)

def run(exe):
    p = subprocess.run([exe, "-c", "-f", os.path.join(BASE, "prog2.jq"), os.path.join(BASE, "cases2.json")],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    return p.returncode, p.stdout.replace(b"\r\n", b"\n").decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")

rb, ob, eb = run(BJQ); rr, orr, er = run(JQ)
print("rc", rb, rr, "err", eb[:200], er[:200])
lb, lr = ob.splitlines(), orr.splitlines()
print("lines", len(lb), len(lr))
mm = [(cases[i], a, b) for i, (a, b) in enumerate(zip(lb, lr)) if a != b]
print("non-global mismatches:", len(mm))
for c, a, b in mm[:25]:
    print("CASE", json.dumps(c, ensure_ascii=False))
    print("  bjq:", a[:260])
    print("  jq :", b[:260])
json.dump([{"case": c, "bjq": a, "jq": b} for c, a, b in mm], open(os.path.join(BASE, "mismatches2.json"), "w"), ensure_ascii=False, indent=1)
