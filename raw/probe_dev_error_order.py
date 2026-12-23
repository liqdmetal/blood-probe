import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

progs = [
    ("1, (1/0)", None),
    ('1, ("a" | sort_by(.))', None),
    ('"s" | walk(isempty(empty), sort_by(.))', None),
    ('"s" | walk(1, sort_by(.))', None),
    ('"s" | walk(true, sort_by(.))', None),
    ('1, error("x")', None),
    ("[1,2] | .[], (.[0] | sort_by(.))", None),
    (".a, (1/0)", '{"a": 5}'),
    ("(.a, (1/0)) | tojson", '{"a": 5}'),
    ('walk(if type == "number" then (., . + 1) else . end)', "[1]"),
]

def run(exe, prog, data):
    p = subprocess.run([exe, "-c", prog], input=(data or "null").encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace").strip()

for prog, data in progs:
    rb, ob, eb = run(BJQ, prog, data)
    rr, orr, er = run(JQ, prog, data)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog, "| input:", data)
    print(f"   bjq rc={rb} out={ob!r} err={eb[:110]!r}")
    print(f"   jq  rc={rr} out={orr!r} err={er[:110]!r}")
