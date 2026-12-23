import os, subprocess, sys

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, "blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

def run(exe, prog, cases):
    p = subprocess.run([exe, "-c", "-f", os.path.join(BASE, prog), os.path.join(BASE, cases)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    return p.returncode, p.stdout.decode("utf-8", "replace").splitlines(), p.stderr.decode("utf-8", "replace")

for label, prog, cases in [("global", "prog.jq", "cases.json"), ("non-global", "prog2.jq", "cases2.json")]:
    rb, lb, eb = run(BJQ, prog, cases)
    rr, lr, er = run(JQ, prog, cases)
    print(f"== {label}: {cases} bjq rc={rb} lines={len(lb)} err={eb[:200]!r} | jq rc={rr} lines={len(lr)} err={er[:200]!r}")
    n = min(len(lb), len(lr))
    mism = [(i, lb[i], lr[i]) for i in range(n) if lb[i] != lr[i]]
    print(f"   mismatched lines: {len(mism)} of {n}")
    for i, a, b in mism[:8]:
        print("   line", i)
        print("     bjq:", a[:260])
        print("     jq :", b[:260])
