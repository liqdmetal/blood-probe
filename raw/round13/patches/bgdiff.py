#!/usr/bin/env python3
"""bgrep vs rg 16.0.0: smart|json|vimgrep SEED SECONDS NEW_BIN [OLD_BIN]. A regression is old==rg and new!=rg."""
import random, subprocess, sys, json, time, re
mode, seed, secs, NEW = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
STRICT = "STRICT" in __import__("os").environ
OLD = sys.argv[5] if len(sys.argv) > 5 else "/home/a3090/blood-r13/tools/bgrep"
RG = "/home/a3090/blood-build/ref/rg"
R = random.Random(seed)
def run(t, a, inp):
    r = subprocess.run([t, "--no-config", "--color", "never"] + a, input=inp, capture_output=True, timeout=20)
    return r.returncode, r.stdout
PR = ["Ll","Lu","L","N","Lowercase","Uppercase","Greek","Alphabetic","Lt","P"]
def lit():
    return R.choice(list("abxyABXY09 _-é") + ["É","ß","ǅ","σ","Σ",r"\.",r"\-",r"\x41",r"\x61",r"\x{e9}",r"\x{C9}",r"\u0042",r"\t",r"\*",r"\[","]","}","&","~","#",":"])
def cls_item(d):
    r = R.random()
    if r < .3: return R.choice(["a","b","A","x","é","É","0",r"\]",r"\-","#",":","."," "])
    if r < .4: return R.choice(["a-z","A-Z","0-9","a-f",r"\x41-\x5a","α-ω"])
    if r < .55: return R.choice([r"\p{%s}",r"\P{%s}"]) % R.choice(PR)
    if r < .75: return "[:" + R.choice(["","^"]) + R.choice(["lower","upper","alpha","digit","space","punct"]) + ":]"
    if r < .9 or d > 1: return R.choice([r"\w",r"\d",r"\s",r"\W",r"\D",r"\pL"])
    return cls(d + 1)
def cls(d=0):
    s = "[" + R.choice(["","","","^"]) + R.choice(["","","","","-","]","--"])
    s += "".join(cls_item(d) for _ in range(R.randint(1, 2)))
    if R.random() < .2: s += R.choice(["&&","--","~~"]) + (cls_item(d))
    return s + R.choice(["","","","-"]) + "]"
def satom(d):
    r = R.random()
    if r < .22: return lit()
    if r < .38: return R.choice([r"\p{%s}",r"\P{%s}"]) % R.choice(PR)
    if r < .42: return R.choice([r"\pL",r"\pN",r"\PL"])
    if r < .52: return R.choice([r"\w",r"\d",r"\W",r"\S",r"\s","."])
    if r < .58: return R.choice([r"\b",r"\B","^","$",r"\b{start}",r"\b{end}",r"\<",r"\>",r"\b{start-half}"])
    if r < .82 or d > 2: return cls()
    return R.choice(["(%s)","(?:%s)","(?i:%s)","(?-i:%s)","(?P<Nm>%s)","(?<n>%s)","(?x: %s # Cmt\n )","(?s-m:%s)"]) % sgen(d + 1)
def sgen(d=0):
    alts = []
    for _ in range(1 if R.random() < .8 else 2):
        s = ""
        for _ in range(R.randint(1, 3 if d == 0 else 2)):
            a = satom(d)
            s += a + (R.choice(["?","*","+","{2}","{1,3}","{1,}","+?"]) if R.random() < .2 and a[-1] not in "^$" else "")
        alts.append(s)
    s = "|".join(alts)
    return (R.choice(["(?i)","(?x)","(?x) "]) + s) if d == 0 and R.random() < .1 else s
W = ["foo","FOO","fooA","FOOa","abc","ABC","aB","é","É","ß","ẞ","ǆ","ǅ","Ǆ","σΣς","x1","X1","a b","A B","-","]","1","  ","B","b","a.b","]a","#x",":","Straße"]
WORDS = ("\n".join(W) + "\n").encode()
def tatom():
    r = R.random()
    if r < .4: return R.choice(["a","b","c","d",r"\n","ab","x"])
    if r < .6: return R.choice([r"\s",r"\w",r"\W",r"\S","[^a]","[^ab]","[ab\\n]","[^x]","(?s:.)","."])
    if r < .72: return R.choice(["^","$",r"\b",r"\B",""] + ([] if STRICT else ["(?-m:^)","(?-m:$)"]))
    return "(?:%s)" % tgen(1) if R.random() < .5 else "(%s)" % tgen(1)
def tgen(d=0):
    alts = []
    for _ in range(1 if R.random() < .6 else 2):
        s = ""
        for _ in range(R.randint(0 if d == 0 and R.random() < .2 else 1, 3)):
            a = tatom() if d < 2 else R.choice("abc")
            s += a + (R.choice(["?","*","+","{1,2}","*?"]) if R.random() < .4 and a not in ("^","$","") else "")
        alts.append(s)
    return "|".join(alts)
def text():
    return "".join(R.choice(["a","b","c","d","ab","cd","\n","\n","\n\n"," ","x","é"]) for _ in range(R.randint(1, 14))).encode() + R.choice([b"", b"\n", b"\n"])
def norm(res):
    rc, out = res
    recs = []
    for l in out.decode("utf-8", "replace").splitlines():
        d = json.loads(l)
        if d["type"] == "summary": d["data"].pop("elapsed_total", None)
        if "stats" in d["data"]:
            for k in ("elapsed", "bytes_printed") + (("bytes_searched", "searches_with_match") if STRICT else ()): d["data"]["stats"].pop(k, None)
        recs.append(d)
    return rc, recs
cases = od = nd = reg = bad = 0
shown = []
t0 = time.time()
while time.time() - t0 < secs:
    if mode == "smart":
        fl = R.choice([["-S"],["-S"],["-S","-o"],["-S","-P"],["-S","-w"],["-S","-F"],["-S","-U"],["-S","-x"],["-S","-c"],["-S","--engine","auto"]])
        pats = [sgen() for _ in range(1 if R.random() < .8 else 2)]
        if "-F" in fl: pats = ["".join(R.choice("abABéÉ x1.") for _ in range(R.randint(1, 3))) for _ in pats]
        inp = WORDS
    else:
        fl = ["-U"] + ([] if mode == "json" else ["--vimgrep"])
        if mode == "json": fl.append("--json")
        for x, p in (["-P"], .2), (["--multiline-dotall"], .1), (["-b"], .1 if mode != "json" and not STRICT else 0), (["-m", str(R.randint(1, 3))], 0 if STRICT else .15), (["-A1"], .1), (["-C1"], .1), (["--passthru"], .05), (["-r", R.choice(["X","","<$0>","[$1]"])], .2 if mode == "json" else 0), (["-N"], .05):
            if R.random() < p: fl += x
        pats = [tgen()]; inp = text()
    a = fl + sum((["-e", p] for p in pats), [])
    ref = run(RG, a, inp)
    if ref[0] not in (0, 1): bad += 1; continue
    new, old = run(NEW, a, inp), run(OLD, a, inp)
    if mode == "json": ref, new, old = norm(ref), norm(new), norm(old)
    cases += 1
    od += old != ref; nd += new != ref
    r = old == ref and new != ref
    reg += r
    if new != ref: shown.append((not r, len(str(a)) + len(inp) if mode != "smart" else len(str(a)), a, inp, ref, new, old == new))
print(f"mode={mode} seed={seed} cases={cases} rejected_by_rg={bad} old_diffs={od} new_diffs={nd} regressions={reg}")
shown.sort(key=lambda x: x[:2])
def br(x):
    if mode != "json": return x
    return x[0], [(d["type"][:2], d["data"].get("line_number"), d["data"].get("lines", {}).get("text"), [(s["start"], s["end"], s.get("replacement",{}).get("text")) for s in d["data"].get("submatches", [])]) if d["type"] in ("match","context") else (d["type"][:2], (d["data"].get("stats") or {})) for d in x[1] if d["type"] != "summary"]
for nr, _, a, inp, ref, new, same in shown[:int(__import__('os').environ.get('SHOW', 12))]:
    print("REG " if not nr else ("old=new" if same else "changed"), a, inp if mode != "smart" else ""); print("   rg ", br(ref)); print("   new", br(new))
