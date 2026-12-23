import os, subprocess, gzip, json

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
BGREP = os.path.join(TOOLS, "bin-bgrep", "bgrep.exe")
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
D = r"C:\Users\Administrator\.cache\tmp\blood-bench\win"
os.makedirs(D, exist_ok=True)

def run(cmd, inp=None):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, input=inp, timeout=30)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

print("=== 1. bjq vs jq output line endings (plain -c on single doc) ===")
for name, exe in (("bjq", BJQ), ("jq", JQ)):
    rc, o, e = run([exe, "-c", ".a"], b'{"a":1}\n')
    print(f"{name}: rc={rc} out={o!r}")

print("=== 2. CRLF NDJSON input ===")
crlf = os.path.join(D, "crlf.ndjson")
open(crlf, "wb").write(b'{"a":1}\r\n{"a":2}\r\n{"a":3}\r\n')
for name, exe in (("bjq", BJQ), ("jq", JQ)):
    rc, o, e = run([exe, "-c", ".a", crlf])
    disp = o.replace(b"\r\n", b"<CRLF>")
    print(f"{name}: rc={rc} out={disp[:80]!r} err={e[:120]!r}")

print("=== 3. bjq single doc with trailing CRLF inside file (CRLF json doc) ===")
p = os.path.join(D, "crlf_one.json")
open(p, "wb").write(b'{\r\n "a": 1\r\n}\r\n')
for name, exe in (("bjq", BJQ), ("jq", JQ)):
    rc, o, e = run([exe, "-c", ".a", p])
    print(f"{name}: rc={rc} out={o!r} err={e[:120]!r}")

print("=== 4. bgrep vs rg CRLF $ anchor ===")
f = os.path.join(D, "crlf.txt")
open(f, "wb").write(b"foo\r\nbar\r\nfoo\r\n")
for name, exe in (("bgrep", BGREP), ("rg", RG)):
    for pat in ("foo$", "foo\\r?$", "^bar$"):
        rc, o, e = run([exe, "-n", pat, f])
        print(f"{name:5s} pat={pat!r:10s} rc={rc} out={o[:60]!r} err={e[:80]!r}")

print("=== 5. bgrep -z on Windows (gzip search) ===")
gz = os.path.join(D, "s.gz")
with gzip.open(gz, "wb") as g:
    g.write(b"alpha needle one\nbeta\nneedle two\n")
for name, exe in (("bgrep", BGREP), ("rg", RG)):
    rc, o, e = run([exe, "-z", "-n", "needle", gz])
    print(f"{name:5s} rc={rc} out={o[:120]!r} err={e[:120]!r}")

print("=== 6. bgrep --json compare keys (elapsed excluded) ===")
rc, o, e = run([BGREP, "--json", "ERROR", os.path.join(D, "crlf.txt")])
print("bgrep --json rc", rc, o[:200], e[:100])
print("=== 7. bjq --version and big-number formatting ===")
for q in ['1e308 * 10', '9007199254740993 + 1', '100000000000000000000', '0.1 + 0.2', '1/3', '-0', '1e-7', '1e21']:
    rb, ob, eb = run([BJQ, "-nc", q]); rr, orr, er = run([JQ, "-nc", q])
    print(f"{q:24s} bjq={ob.strip()!r} jq={orr.strip()!r} same={ob.strip()==orr.strip()}")
