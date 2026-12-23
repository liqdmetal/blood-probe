import json, subprocess, sys

exe_bjq = sys.argv[1]
exe_jq = sys.argv[2]

cases = [
    ('1 | walk(1, error("boom"))', None),
    ('"s" | walk(1, error("boom"))', None),
    ('{"a":1} | walk(if type == "number" then (5, error("boom")) else . end)', None),
    ('{"a":1} | walk(if type == "number" then (5, 6) else . end)', None),
    ('{"a":1,"b":2} | walk(if type == "number" then (., . * 10) else . end)', None),
    ('[1] | walk(if type == "number" then (5, 6) else . end)', None),
    ('reduce (1) as $x (0; ($x, error("e")))', None),
    ('reduce (1) as $x (0; . + 1, . + 2)', None),
    ('reduce (1, 2) as $x (0; . + $x, . * 100)', None),
    ('{"a":1} | with_entries(.value |= (5, error("x")))', None),
    ('[1] | map(5, error("x"))', None),
]

def run(exe, prog, data):
    p = subprocess.run([exe, "-c", prog], input=(data or "null").encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace").strip()

for prog, data in cases:
    rb, ob, eb = run(exe_bjq, prog, data)
    rr, orr, er = run(exe_jq, prog, data)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    if not same:
        print(f"   bjq rc={rb} out={ob!r} err={eb[:90]!r}")
        print(f"   jq  rc={rr} out={orr!r} err={er[:90]!r}")
