import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

progs = [
    '[2024,2,15] | strftime("%Y-%m-%dT%H:%M:%SZ")',
    '[2024,2,15] | strftime("%Y-%m-%d %H:%M:%S")',
    '[2024,8,21] | mktime',
    '[2024,2,15,0,0,0] | mktime',
    '[2024,2,15,1,2,3] | mktime',
    '[2024,2] | strftime("%Y-%m-%d")',
    '[2024] | strftime("%Y-%m-%d")',
    '[2024,2,15,1] | strftime("%Y-%m-%d %H:%M:%S")',
    '[2024,2,15,0,0,0] | mktime | gmtime | strftime("%Y-%m-%dT%H:%M:%SZ")',
    '0 | strftime("%Y-%m-%dT%H:%M:%SZ")',
    '0 | strflocaltime("%Y-%m-%dT%H:%M:%SZ")',
    '0 | gmtime | strftime("%Y-%m-%dT%H:%M:%SZ")',
    '"2024-03-15T00:00:00Z" | fromdate | todate',
    'have_decnum',
    '12345678901234567890 + 0',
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
        print(f"   bjq rc={rb} out={ob!r} err={eb[:110]!r}")
        print(f"   jq  rc={rr} out={orr!r} err={er[:110]!r}")
