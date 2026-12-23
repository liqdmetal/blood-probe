import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

progs = [
    '[] | strftime("%Y-%m-%d")',
    '[] | mktime',
    '[2024] | mktime',
    '[2024,2,15] | mktime',
    '[2024,2,15] | strftime("%j %A")',
    '["x"] | strftime("%Y")',
    '["x"] | mktime',
    '[2024,null] | mktime',
    '[2024,2,15,0,0,0,4,0,99] | strftime("%Y-%m-%d")',
    '[2024.5,2,15] | strftime("%Y-%m-%d")',
    '[2024,-1,15] | strftime("%Y-%m-%d")',
    '[2024,2,15,1,2,3] | strftime("%s")',
    '[2024,2,15] | strftime("%s")',
    '[2024,2,15] | strflocaltime("%Y-%m-%dT%H:%M:%SZ")',
    '[2024,2,15,0,0,0,4,0] | mktime',
    '[2024,2,15,0,0,0] | todate?',
]

def run(exe, prog):
    p = subprocess.run([exe, "-c", prog], input=b"null", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n").strip(), p.stderr.decode("utf-8", "replace").strip()

for prog in progs:
    rb, ob, eb = run(BJQ, prog)
    rr, orr, er = run(JQ, prog)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    print(f"   bjq rc={rb} out={ob!r} err={eb[:90]!r}")
    print(f"   jq  rc={rr} out={orr!r} err={er[:90]!r}")
