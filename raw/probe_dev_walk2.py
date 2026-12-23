import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

cases = [
    ('"s" | walk(1, error("boom"))', None),
    ('"s" | (1, error("boom"))', None),
    ('1 | walk(1, error("boom"))', None),
    ('1 | (1, error("boom"))', None),
    ('[1] | walk(if type == "number" then (5, error("boom")) else . end)', None),
    ('{"a":1} | walk(if type == "number" then (5, error("boom")) else . end)', None),
    ('[1] | walk(5, error("boom"))', None),
    ('[1] | map(5, error("boom"))', None),
    ('"s" | walk(5, 6)', None),
    ('"s" | walk(empty)', None),
]

def run(exe, prog, data):
    p = subprocess.run([exe, "-c", prog], input=(data or "null").encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace").strip()

for prog, data in cases:
    rb, ob, eb = run(BJQ, prog, data)
    rr, orr, er = run(JQ, prog, data)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    print(f"   bjq rc={rb} out={ob!r} err={eb[:90]!r}")
    print(f"   jq  rc={rr} out={orr!r} err={er[:90]!r}")
