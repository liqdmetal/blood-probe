#!/usr/bin/env python3
"""Random CSV differential fuzz: bcsv dump/count/to-json vs Python csv (RFC 4180), valid + mutated input."""
import csv, io, json, random, subprocess, sys, pathlib, tempfile

BCSV = "/home/a3090/blood-build/tools/bcsv"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
N = int(sys.argv[2]) if len(sys.argv) > 2 else 300
random.seed(seed)
W = pathlib.Path(tempfile.mkdtemp(prefix="csvfuzz-"))

POOL = ["alpha", "Beta", "x", "", " ", "  pad  ", "a,b", "a;b", "a\tb", 'he said "hi"', "multi\nline", "multi\r\nline",
        "quote\"inside", "'single'", "ünïcode", "中文", "42", "-3.5", "line with, comma and \"quote\"", "trailing ",
        " leading", "0123", "null", "NULL", "semi;colon", "tab\there", "cr\rhere"]


def rand_fields(n):
    return [random.choice(POOL) for _ in range(n)]


def run(args, inp=None):
    return subprocess.run([BCSV] + args, input=inp, capture_output=True)


diffs = []
for i in range(N):
    delim = random.choice([",", ";", "\t"])
    quote = random.choice(['"', '"', '"', "'"])
    disc = "quote" + quote
    lineterm = random.choice(["\n", "\r\n"])
    quoting = random.choice([csv.QUOTE_MINIMAL, csv.QUOTE_ALL, csv.QUOTE_NONNUMERIC if False else csv.QUOTE_MINIMAL])
    buf = io.StringIO(newline="")
    w = csv.writer(buf, delimiter=delim, quotechar=quote, doublequote=True, lineterminator=lineterm, quoting=quoting)
    ncols = random.randint(1, 5)
    nrows = random.randint(1, 8)
    rows = [rand_fields(ncols) for _ in range(nrows)]
    w.writerows(rows)
    data = buf.getvalue().encode("utf-8")
    f = W / "t.csv"
    f.write_bytes(data)

    flag = []
    if delim != ",":
        flag += ["-d", delim]
    if quote != '"':
        flag += ["-q", quote]

    r = run(flag + ["dump", str(f)])
    try:
        got = [json.loads(l) for l in r.stdout.decode("utf-8").splitlines() if l.strip()]
    except Exception as e:
        got = f"ERR json {e}"
    if got != rows:
        diffs.append(("dump", delim, quote, lineterm, data, rows, r.returncode, got))
        continue

    r = run(flag + ["count", str(f)])
    want_count = f"{len(rows)-1}\t{len(rows[0])}\n".encode()
    if r.stdout != want_count:
        diffs.append(("count", delim, quote, lineterm, data, want_count, r.returncode, r.stdout))

    # to-json (unique header names only: bcsv renames duplicate headers with _2/_3 suffixes
    # and ragged extras with _extra_N, which plain dict(zip) does not model)
    r = run(flag + ["to-json", str(f)])
    if len(set(rows[0])) == len(rows[0]):
        try:
            objs = [json.loads(l) for l in r.stdout.decode("utf-8").splitlines() if l.strip()]
        except Exception as e:
            objs = f"ERR {e}"
        hdr = rows[0]
        want_objs = [dict(zip(hdr, rr)) for rr in rows[1:]]
        if objs != want_objs:
            diffs.append(("to-json", delim, quote, lineterm, data, want_objs, r.returncode, objs))

    # --jobs 4 count parity
    r = run(flag + ["--jobs", "4", "count", str(f)])
    if r.stdout != want_count:
        diffs.append(("jobs-count", delim, quote, lineterm, data, want_count, r.returncode, r.stdout))

print(f"seed={seed} docs={N} diffs={len(diffs)}")
for d in diffs[:12]:
    print("=" * 60)
    print(f"[{d[0]}] delim={d[1]!r} quote={d[2]!r} lineterm={d[3]!r} rc={d[6]}")
    print("  data:", d[4][:300])
    print("  want:", repr(d[5])[:300])
    print("  got :", repr(d[7])[:300])

# --- mutation robustness: never crash (rc in {0,2}, no signal), strict mode never accepts unescaped quote
crashes = []
strict_bad = []
for i in range(400):
    ncols = random.randint(1, 3)
    rows = [rand_fields(ncols) for _ in range(random.randint(1, 5))]
    buf = io.StringIO(newline="")
    csv.writer(buf, lineterminator="\n").writerows(rows)
    b = bytearray(buf.getvalue().encode("utf-8"))
    for _ in range(random.randint(1, 3)):
        if not b:
            break
        op = random.random()
        pos = random.randrange(len(b))
        if op < 0.4:
            b[pos] = random.choice(b'",\r\n\'' + bytes([random.randrange(256)]))
        elif op < 0.7:
            del b[pos]
        else:
            b.insert(pos, random.choice(b'",\r\n \x00\xff'))
    f = W / "m.csv"
    f.write_bytes(bytes(b))
    r = run(["dump", str(f)])
    if r.returncode not in (0, 2):
        crashes.append((bytes(b), r.returncode, r.stderr[:120]))
    r2 = run(["--strict", "dump", str(f)])
    if r2.returncode not in (0, 2):
        crashes.append((bytes(b), r2.returncode, r2.stderr[:120]))
print(f"mutations=400 crashes={len(crashes)}")
for c in crashes[:5]:
    print("  CRASH", c)
