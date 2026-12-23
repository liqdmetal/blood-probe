import os, subprocess, sys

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

passed = failed = 0
fail_list = []
for b in blocks:
    if b[0].startswith("%%FAIL"):
        prog = b[1]
        rb, ob, eb = run(BJQ, prog, "null")
        if rb == 0:
            failed += 1; fail_list.append(("FAIL-should-error", prog, "", f"bjq rc=0 out={ob[:80]!r}", "expected compile/run error"))
        else:
            passed += 1
        continue
    prog = b[0]
    inp = b[1] if len(b) > 1 else "null"
    exp = "\n".join(b[2:]) + ("\n" if len(b) > 2 else "")
    rb, ob, eb = run(BJQ, prog, inp)
    rr, orr, er = run(JQ, prog, inp)
    ok_b = (ob == exp)
    ok_j = (orr == exp)
    if ok_b:
        passed += 1
    else:
        failed += 1
        fail_list.append(("MISMATCH", prog, inp, f"bjq rc={rb} out={ob[:160]!r} err={eb[:100]!r}", f"exp={exp[:160]!r} | jq_ok={ok_j} jq rc={rr} out={orr[:120]!r} err={er[:80]!r}"))

print(f"blocks={len(blocks)} passed={passed} failed={failed}")
for kind, prog, inp, got, exp in fail_list[:30]:
    print(f"--- {kind}: {prog}")
    print(f"    input: {inp[:110]}")
    print(f"    bjq  : {got}")
    print(f"    exp  : {exp}")
