import os, subprocess

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")
TEST = os.path.join(BASE, "jq.test")

lines = open(TEST, encoding="utf-8").read().splitlines()
lines = [l for l in lines if not l.startswith("#")]
blocks, cur = [], []
for l in lines:
    if l.strip() == "":
        if cur:
            blocks.append(cur); cur = []
    else:
        cur.append(l)
if cur: blocks.append(cur)

def run(exe, prog, inp):
    try:
        p = subprocess.run([exe, "-c", prog], input=(inp + "\n").encode("utf-8"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), p.stderr.decode("utf-8", "replace").strip()
    except subprocess.TimeoutExpired:
        return "TIMEOUT", "", ""

same = diff = 0
diffs = []
fails_kind = 0
for b in blocks:
    if b[0].startswith("%%FAIL"):
        prog = b[1]
        rb, ob, eb = run(BJQ, prog, "null")
        rr, orr, er = run(JQ, prog, "null")
        both_fail = (rb != 0 and rr != 0)
        if (rb == 0) == (rr == 0):
            same += 1
        else:
            diff += 1
            diffs.append(("FAIL-CLASS", prog, "", f"bjq rc={rb} out={ob[:100]!r} err={eb[:110]!r}", f"jq rc={rr} out={orr[:100]!r} err={er[:110]!r}"))
        continue
    prog = b[0]
    inp = b[1] if len(b) > 1 else "null"
    rb, ob, eb = run(BJQ, prog, inp)
    rr, orr, er = run(JQ, prog, inp)
    if rb == rr and ob == orr:
        same += 1
    else:
        diff += 1
        diffs.append(("MISMATCH", prog, inp, f"bjq rc={rb} out={ob[:180]!r} err={eb[:110]!r}", f"jq rc={rr} out={orr[:180]!r} err={er[:110]!r}"))

print(f"blocks={len(blocks)} same={same} diff={diff}")
for kind, prog, inp, got, exp in diffs[:40]:
    print(f"--- {kind}: {prog}")
    print(f"    input: {inp[:120]}")
    print(f"    bjq  : {got}")
    print(f"    jq   : {exp}")
