import os, subprocess
TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
def run(exe, prog):
    p = subprocess.run([exe, "-nc", prog], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.replace(b"\r\n", b"\n").decode("utf-8", "replace").strip(), p.stderr.replace(b"\r\n", b"\n").decode("utf-8", "replace").strip()
progs = [
 '"abc" | [match("a|"; "g") | [.offset, .string]]',
 '"ab" | [match("a|"; "g") | [.offset, .string]]',
 '"aab" | [match("a|"; "g") | [.offset, .string]]',
 '"aaa" | [match("a|b"; "g") | [.offset, .string]]',
 '"abc" | [match("a*"; "g") | [.offset, .string]]',
 '"abc" | [match("b?"; "g") | [.offset, .string]]',
 '"abc" | [match("(|a)"; "g") | [.offset, .string]]',
 '"abc" | gsub("a|"; "X")',
 '"abc" | [scan("a|")]',
 '"abc" | [splits("a|")]',
 '"abc" | [match("(?:a)?"; "g") | [.offset, .string]]',
 '"xabc" | [match("x|a|"; "g") | [.offset, .string]]',
 '"1a1" | [match("[0-9]|"; "g") | [.offset, .string]]',
 '"abc" | [match("a|b|"; "g") | [.offset, .string]]',
 '"ab" | [match("(a)(|b)"; "g") | [.offset, .string]]',
 '"Stra\\u00dfe" | test("strasse"; "i")',
 '"\\u00df" | test("ss"; "i")',
 '"\\u00df" | test("\\u1e9e"; "i")',
 '"\\u03c2" | test("\\u03c3"; "i")',
 '"stra\\u00dfe" | ascii_upcase',
 '"Stra\\u00dfe" | test("STRA\\u00dfE"; "i")',
 '"\\ufb01" | test("fi"; "i")',
 '"\\u0130" | test("i"; "i")',
 '"i" | test("\\u0130"; "i")',
 '"\\u01f0" | test("j\\u030c"; "i")',
]
for p in progs:
    rb, ob, eb = run(BJQ, p); rr, orr, er = run(JQ, p)
    same = (rb == rr and ob == orr)
    print(("SAME  " if same else "DIFF  ") + p)
    if not same:
        print(f"    bjq rc={rb} out={ob[:160]!r} err={eb[:140]!r}")
        print(f"    jq  rc={rr} out={orr[:160]!r} err={er[:140]!r}")
