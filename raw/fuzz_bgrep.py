import os, random, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BGREP = os.path.join(TOOLS, "bin-bgrep", "bgrep.exe")
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\bgrep-fuzz"
os.makedirs(BASE, exist_ok=True)

rng = random.Random(4242)
WORDS = ["alpha", "beta", "Gamma", "café", "Straße", "Σigma", "σ", "ς", "漢字", "Привет", "x1", "a_b",
         "foo.bar", "naïve", "İstanbul", "ﬁle", "3.14", "  spaced  ", "line-end"]
lines = []
for i in range(240):
    n = rng.randint(1, 4)
    lines.append(" ".join(rng.choice(WORDS) for _ in range(n)))
# a couple of empty and ascii-only lines
lines += ["", "only ascii words here", "tab\there", "dash-end-"]
corpus = os.path.join(BASE, "corpus.txt")
open(corpus, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")

ATOMS = ["a", "é", "ß", "σ", "ς", "漢", "1", " ", "p", "e", "\\d", "\\w", "\\s", "\\S", "\\D",
         "[ab]", "[a-z]", "[0-9]", "[^a]", "[éà]", ".", "\\p{L}", "\\p{Lu}", "\\p{Nd}", "\\p{Greek}", "\\p{Han}", "\\b", "\\B", "^", "$"]
QT = ["", "", "", "*", "+", "?", "*?", "+?", "{1,2}", "{2}"]

def pat(depth=0):
    r = rng.random()
    if depth > 2 or r < 0.4:
        a = rng.choice(ATOMS)
        if a in ("\\b", "\\B", "^", "$"):
            return a + (rng.choice(["a", "\\w+", ".", "é"]) if rng.random() < 0.5 else "")
        return a + rng.choice(QT)
    if r < 0.6:
        return pat(depth+1) + pat(depth+1)
    if r < 0.75:
        return "(" + pat(depth+1) + ")"
    if r < 0.85:
        return "(?:" + pat(depth+1) + ")"
    return "(" + pat(depth+1) + "|" + pat(depth+1) + ")"

pats = []
while len(pats) < 220:
    p = pat()
    if any(x in p for x in ["**", "++", "??"]):
        continue
    if p in pats:
        continue
    pats.append(p)

def run(exe, args):
    try:
        p = subprocess.run([exe] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

diffs = {"count": [], "errors": []}
for p in pats:
    for flags in ([], ["-i"]):
        rb, ob, eb = run(BGREP, ["-c"] + flags + ["--", p, corpus])
        rr, orr, er = run(RG, ["-c"] + flags + ["--", p, corpus])
        # rg exits 1 when no match; -c prints nothing; normalize rc
        nrc = 0 if (rb == 1 and ob.strip() == b"") else rb
        nrr = 0 if (rr == 1 and orr.strip() == b"") else rr
        if nrc == nrr and ob.strip() == orr.strip():
            continue
        rec = {"pat": p, "flags": flags, "b_rc": rb, "r_rc": rr, "b": ob[:200].decode(errors="replace"), "r": orr[:200].decode(errors="replace"),
               "b_err": eb[:200].decode(errors="replace"), "r_err": er[:200].decode(errors="replace")}
        if (rb not in (0, 1)) or (rr not in (0, 1)):
            diffs["errors"].append(rec)
        else:
            diffs["count"].append(rec)

print("patterns:", len(pats), "count diffs:", len(diffs["count"]), "error diffs:", len(diffs["errors"]))
for rec in diffs["count"][:20]:
    print("COUNT", rec["flags"], repr(rec["pat"]), "| bgrep", rec["b_rc"], repr(rec["b"]), "| rg", rec["r_rc"], repr(rec["r"]))
for rec in diffs["errors"][:15]:
    print("ERR", rec["flags"], repr(rec["pat"]), "| bgrep", rec["b_rc"], repr(rec["b_err"][:120]), "| rg", rec["r_rc"], repr(rec["r_err"][:120]))
import json
json.dump(diffs, open(os.path.join(BASE, "diffs.json"), "w"), ensure_ascii=False, indent=1)
