import os, subprocess, sys

BASE = os.path.expanduser("~/blood-build")
BJQ = os.environ.get("BJQ", os.path.join(BASE, "bjq-dev"))
JQ = os.path.join(BASE, "jq")

progs = [
    '{"a":1,"b":2} | walk(if type == "number" then empty else . end)',
    '[1,2] | walk(if type == "number" then empty else . end)',
    '{"a":1} | walk(empty)',
    '{"a":1} | walk(if type == "object" then empty else . end)',
    '{"a":[1,2]} | walk(if type == "array" then (sort, error("boom")) else . end)',
    '{"a":[1,2]} | walk(if type == "number" then (5, error("boom")) else . end)',
    '[[1]] | walk(if type == "array" then (., error("boom")) else . end)',
    '{"a":{"b":1}} | walk(if type == "number" then (5, 6) else . end)',
    '{"a":{"b":1}} | walk(if type == "number" then empty else . end)',
    '{"a":1} | walk(if type == "object" then (., .) else . end)',
    '[1] | walk(if type == "array" then (., .) else . end)',
    '{"a":1,"b":2} | walk(if type == "number" then (., error("boom")) else . end)',
    '1 | walk(1, error("boom"))',
    '"x" | walk(if type == "string" then ("a","b",error("boom")) else . end)',
    '[{"a":1},{"a":2}] | walk(if type == "number" then (., error("boom")) else . end)',
    '{"a":[1]} | walk(if type == "array" then error("boom") else . end)',
]

def run(exe, prog):
    p = subprocess.run([exe, "-c", prog], input=b"null", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n").strip(), p.stderr.decode("utf-8", "replace").strip()

for prog in progs:
    rb, ob, eb = run(BJQ, prog)
    rr, orr, er = run(JQ, prog)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    if not same:
        print(f"   bjq rc={rb} out={ob[:160]!r} err={eb[:90]!r}")
        print(f"   jq  rc={rr} out={orr[:160]!r} err={er[:90]!r}")
