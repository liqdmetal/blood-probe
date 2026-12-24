#!/usr/bin/env python3
"""bmd vs cmark: list|mail SEED SECONDS NEW [OLD]. list = CommonMark, cmark 0.31.2; mail = GFM, cmark-gfm."""
import random, subprocess, sys, time, re
mode, seed, secs, NEW = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
OLD = sys.argv[5] if len(sys.argv) > 5 else "/home/a3090/blood-r13/tools/bmd"
REF = "/home/a3090/blood-build/ref/"
R = random.Random(seed)
if mode == "list":
    ref = [REF + "cmark-0.31.2", "--unsafe"]; fl = ["--commonmark", "--html", "--unsafe-html"]
else:
    ref = [REF + "cmark-gfm", "--unsafe"] + sum((["-e", x] for x in "autolink table strikethrough tagfilter tasklist".split()), []); fl = ["--gfm", "--html", "--unsafe-html"]
def run(c, i): return subprocess.run(c, input=i.encode(), capture_output=True, timeout=20).stdout
def doc_list():
    out = []
    mk = R.choice(["1.", "-", "1)", "*"])
    for _ in range(R.randint(2, 7)):
        r = R.random()
        c = R.choice(["<style>", "<pre>", "<script>", "<?php", "<![CDATA[", "<!-- c", "<!X", "<div>", "a", "b", "</style>", "</pre>", "-->", "?>", "]]>", "<style>x</style>", "> <pre>", "> q", "```", "- <pre>", "# h", ""])
        w = len(mk) + 1
        if r < .45: out.append(mk + " " + c)
        elif r < .8: out.append(" " * w + c)
        else: out.append(c)
        if R.random() < .45: out += [R.choice(["", "", "   ", ""])] * R.randint(1, 2)
    return "\n".join(out) + "\n"
A = ["a","b","w","ww","1","é",r"\_",r"\.",r"\+",r"\-",r"\@","@","@","@b.c","_",".","-","+","\\\\","\\",r"\*",r"\!"," "," ","\n","mailto:","xmpp:","/","*","**","`","~","x@y.z",r"p\_q@r.st",r"\a","https://a.b/","www.a.b","(",")",":","|","[","](u)","!"]
L = ["a","b","w","ww","1","x.y",r"\_",r"\.",r"\+",r"\-","_",".","-","+","\\\\",r"\a",r"\*","é","/"]
D = ["b","c","d","b","c",".",".",r"\.",r"\-",r"\_","-","_"]
def word():
    r = R.random()
    if r < .15: return R.choice(["x", "`c`", "**b**", "*i*", "[l](u)", "[l]", "https://a.b/x", "www.a.b", r"\*", "~~s~~", "é", "&amp;", "<b>"])
    pre = R.choice(["", "", "", "", "(", "*", "**", "mailto:", "xmpp:", r"\!", "é", "~~", "[", '"'])
    s = pre + "".join(R.choice(L) for _ in range(R.randint(1, 4))) + R.choice(["@", "@", "@", "@", r"\@"]) + R.choice("bcd") + "".join(R.choice(D) for _ in range(R.randint(1, 5))) + R.choice(["", "", ".", "!", r"\!", r"\.", ")", ",", "/x", r"/x\.y"])
    return s + {"*": "*", "**": "**", "~~": "~~", "[": "]"}.get(pre, "")
def doc_mail():
    s = R.choice([" ", " ", "\n"]).join(word() for _ in range(R.randint(1, 4)))
    if R.random() < .1: s = "| h |\n|---|\n| " + s.replace("\n", " ") + " |"
    return s + "\n"
cases = od = nd = reg = 0; bad = []
t0 = time.time()
while time.time() - t0 < secs:
    docs = [(doc_list if mode == "list" else doc_mail)() for _ in range(1)]
    d = docs[0]
    if mode == "mail" and re.search(r"@[^\s@]*\.[-_.]", re.sub(r"\\([._+@-])", r"\1", d)): continue
    if mode == "mail" and "_" in d.replace("\\_", ""): continue  # NOUS: emphasis runs before cmark links addresses
    a, n, o = run(ref, d), run([NEW] + fl, d), run([OLD] + fl, d)
    cases += 1; od += o != a; nd += n != a
    r = o == a and n != a; reg += r
    if n != a: bad.append((not r, len(d), d, a, n, o == n))
print(f"mode={mode} seed={seed} cases={cases} old_diffs={od} new_diffs={nd} regressions={reg}")
bad.sort(key=lambda x: x[:2])
for nr, _, d, a, n, same in bad[:int(__import__('os').environ.get('SHOW', 12))]:
    print("REG " if not nr else ("old=new" if same else "changed"), repr(d)); print("   ref", a); print("   new", n)
