#!/usr/bin/env python3
"""bhash vs sha256sum + official BLAKE3 test vectors."""
import hashlib, json, os, pathlib, subprocess, tempfile, urllib.request

BHASH = "/home/a3090/blood-build/tools/bhash"
VEC = pathlib.Path("/home/a3090/blood-build/ref/corpus/blake3-test-vectors.json")
if not VEC.exists():
    urllib.request.urlretrieve(
        "https://raw.githubusercontent.com/BLAKE3-team/BLAKE3/master/test_vectors/test_vectors.json", VEC)
vectors = json.loads(VEC.read_text())

# --- BLAKE3 official vectors: input_len, keyed, hash
tmpd = pathlib.Path(tempfile.mkdtemp(prefix="bhash-"))
fails = []
checked = 0
cases_all = vectors["cases"]
for c in cases_all:
    n = c["input_len"]
    data = bytes((i % 251) for i in range(n))
    f = tmpd / "d.bin"
    f.write_bytes(data)
    r = subprocess.run([BHASH, "--blake3", str(f)], capture_output=True)
    got = r.stdout.decode().split()[0] if r.returncode == 0 and r.stdout else f"rc={r.returncode}"
    checked += 1
    if not c["hash"].startswith(got):
        fails.append((n, c["hash"], got))
print(f"BLAKE3 official vectors: checked={checked} fails={len(fails)}")
for f in fails[:10]:
    print("  FAIL", f)

# --- sha256 vs hashlib on assorted inputs
inputs = [b"", b"abc", b"\x00" * 64, bytes(range(256)), b"hello\n" * 1000,
          b"\xff\xfe\xfd" * 33, os.urandom(100000)]
sfails = 0
for i, d in enumerate(inputs):
    f = tmpd / f"s{i}.bin"
    f.write_bytes(d)
    r = subprocess.run([BHASH, "--sha256", str(f)], capture_output=True)
    got = r.stdout.decode().split()[0] if r.returncode == 0 else "ERR"
    want = hashlib.sha256(d).hexdigest()
    if got != want:
        sfails += 1
        print("  SHA256 FAIL", i, want, got)
    # --tag format
    rt = subprocess.run([BHASH, "--sha256", "--tag", str(f)], capture_output=True)
    want_tag = f"SHA256 ({f}) = {want}\n"
    if rt.stdout.decode() != want_tag:
        sfails += 1
        print("  TAG FAIL", i, repr(rt.stdout.decode()), repr(want_tag))
print(f"sha256 inputs={len(inputs)} (raw+tag) fails={sfails}")

# --- check mode vs sha256sum output
f1 = tmpd / "c1.txt"; f1.write_bytes(b"one\n")
f2 = tmpd / "c2.txt"; f2.write_bytes(b"two\n")
lines = []
for p in (f1, f2):
    lines.append(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + str(p) + "\n")
sums = tmpd / "SUMS"
sums.write_text("".join(lines))
r = subprocess.run([BHASH, "--sha256", "-c", str(sums)], capture_output=True)
print("check all-good: rc", r.returncode, r.stdout.decode().strip().replace("\n", " | "))
f2.write_bytes(b"TWO\n")
r = subprocess.run([BHASH, "--sha256", "-c", str(sums)], capture_output=True)
print("check one-bad : rc", r.returncode, r.stdout.decode().strip().replace("\n", " | "),
      " stderr:", r.stderr.decode().strip()[:80])
r = subprocess.run([BHASH, "--sha256", "-c", "-q", str(sums)], capture_output=True)
print("check -q      : rc", r.returncode, repr(r.stdout.decode()), " stderr:", r.stderr.decode().strip()[:80])
r = subprocess.run([BHASH, "--sha256", str(tmpd / "missing")], capture_output=True)
print("missing file  : rc", r.returncode, "stderr:", r.stderr.decode().strip()[:80])
r = subprocess.run([BHASH, "--sha256", "-c", str(tmpd / "nosums")], capture_output=True)
print("missing sums  : rc", r.returncode, "stderr:", r.stderr.decode().strip()[:80])
pl = ("x\n")
r1 = subprocess.run(["sha256sum", "-c", str(sums)], capture_output=True)
r2 = subprocess.run([BHASH, "--sha256", "-c", str(sums)], capture_output=True)
print("sha256sum -c one-bad rc:", r1.returncode, "bhash rc:", r2.returncode)
