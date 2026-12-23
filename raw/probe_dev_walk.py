import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

cases = [
    ("1 | walk(1, 2)", None),
    ("[1] | walk(1, 2)", None),
    ('{"a": 1} | walk(1, 2)', None),
    ("[1] | walk(empty)", None),
    ("[1] | walk(. , .)", None),
    ('[1] | walk(if type == "number" then (1, 2) else . end)', None),
    ('[1] | walk(if type == "number" then error("boom") else . end)', None),
    ('[1] | walk(if type == "number" then (5, error("boom")) else . end)', None),
    ('1 | walk(if type == "number" then (1,2) else . end)', None),
    ('[[1]] | walk(if type == "array" then (., reverse) else . end) | tojson', None),
]

def run(exe, prog, data):
    p = subprocess.run([exe, "-c", prog], input=(data or "null").encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace").strip()

for prog, data in cases:
    rb, ob, eb = run(BJQ, prog, data)
    rr, orr, er = run(JQ, prog, data)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    if not same:
        print(f"   bjq rc={rb} out={ob!r} err={eb[:120]!r}")
        print(f"   jq  rc={rr} out={orr!r} err={er[:120]!r}")
