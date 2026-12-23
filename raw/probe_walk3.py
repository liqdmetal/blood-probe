import subprocess, sys

exe_bjq = sys.argv[1]
exe_jq = sys.argv[2]

cases = [
    '{"a":{"b":1}} | walk(if type == "number" then (5, error("boom")) else . end)',
    '{"a":1} | walk(if type == "number" then (5, empty) else . end)',
    '1 | walk(1, empty)',
    '{"a":1} | walk(if type == "object" then (., {z:0}) else . end)',
    '{"a":1} | walk(if type == "number" then (. + 1, error("boom")) else . end)',
    '{"a":1} | walk(if type == "object" then error("boom") else . end)',
    '{"a":1} | walk(if type == "object" then (error("boom"), .) else . end)',
    '1 | walk(error("boom"), 1)',
    '[1,2] | walk(if type == "array" then (sort, error("boom")) else . end)',
    '"x" | walk(if type == "string" then ("a", "b", error("boom")) else . end)',
]

def run(exe, prog):
    p = subprocess.run([exe, "-c", prog], input=b"null", stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
    return p.returncode, p.stdout.decode("utf-8", "replace").replace("\r\n", "\n"), p.stderr.decode("utf-8", "replace").strip()

for prog in cases:
    rb, ob, eb = run(exe_bjq, prog)
    rr, orr, er = run(exe_jq, prog)
    same = (rb == rr and ob == orr)
    print(("SAME " if same else "DIFF ") + prog)
    if not same:
        print(f"   bjq rc={rb} out={ob!r} err={eb[:80]!r}")
        print(f"   jq  rc={rr} out={orr!r} err={er[:80]!r}")
