import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

progs = [
    '0 | strftime("")',
    '0 | strflocaltime("")',
    '[2024,2,15,0,0,0,0,0] | strftime("")',
    '0 | strftime("" | ., @uri)',
    '"2024-03-15" | strptime("%Y-%m-%d") | mktime',
    '0 | gmtime | strftime("")',
    '0 | strftime("%")',
    '0 | strftime("%Q")',
]
def run(exe, prog):
    p = subprocess.run([exe, "-c", prog], input=b"null", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n").strip(), p.stderr.decode("utf-8", "replace").strip()
for prog in progs:
    rb, ob, eb = run(BJQ, prog)
    rr, orr, er = run(JQ, prog)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    print(f"   bjq rc={rb} out={ob[:100]!r} err={eb[:90]!r}")
    print(f"   jq  rc={rr} out={orr[:100]!r} err={er[:90]!r}")
