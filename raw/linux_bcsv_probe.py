#!/usr/bin/env python3
"""bcsv 0.1.3 vs Python csv module (RFC 4180) on a crafted corpus."""
import csv, io, json, subprocess, tempfile, pathlib, math

BCSV = "/home/a3090/blood-build/tools/bcsv"
D = pathlib.Path(tempfile.mkdtemp(prefix="bcsv-"))
results = []


def run(args, inp=None):
    return subprocess.run([BCSV] + args, input=inp, capture_output=True)


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(detail)[:300]) if not cond and detail else ""))


def pyparse(data, delimiter=",", quote='"'):
    rows = list(csv.reader(io.StringIO(data, newline=""), delimiter=delimiter, quotechar=quote))
    return rows

# ---- corpus 1: RFC 4180 with CRLF, quotes, newline in quotes, unicode
c1 = ('name,desc,amount\r\n'
      '"Smith, John","He said ""hi""",1234.50\r\n'
      'plain,"multi\nline",7\r\n'
      ' leading ,trailing ,0\r\n'
      '"a","b","c"\r\n').encode()
f1 = D / "c1.csv"; f1.write_bytes(c1)
rows = pyparse(c1.decode())
hdr, body = rows[0], rows[1:]

r = run(["count", str(f1)])
check("count c1", r.stdout.decode().strip() == f"{len(body)}\t{len(hdr)}", r.stdout)

r = run(["dump", str(f1)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("dump c1 == python rows", got == rows, (got, rows))

r = run(["to-json", str(f1)])
objs = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("to-json c1", objs == [dict(zip(hdr, row)) for row in body], objs[:2])

r = run(["headers", str(f1)])
want_h = "".join(f"{i+1}\t{h}\n" for i, h in enumerate(hdr))
check("headers c1", r.stdout.decode() == want_h, repr(r.stdout.decode()))

# select reorder/dup by name and index
r = run(["select", "amount,name,amount", str(f1)])
sel = pyparse(r.stdout.decode())
check("select reorder+dup", sel == [[hdr[2], hdr[0], hdr[2]]] + [[row[2], row[0], row[2]] for row in body], sel[:2])
r = run(["select", "3,1", str(f1)])
sel = pyparse(r.stdout.decode())
check("select indices", sel == [[hdr[2], hdr[0]]] + [[row[2], row[0]] for row in body], sel[:2])

# slice
r = run(["slice", "--start", "1", "--len", "2", str(f1)])
sl = pyparse(r.stdout.decode())
check("slice 1,2", sl == [hdr] + body[1:3], sl)
# index + slice
ri = run(["index", str(f1)])
r2 = run(["slice", "--start", "1", "--len", "2", str(f1)])
check("index builds", (D / "c1.csv.idx").exists(), ri.stderr)
check("slice via index == streaming", pyparse(r2.stdout.decode()) == sl)

# filter == numeric / string
r = run(["filter", "name", "==", "plain", str(f1)])
fl = pyparse(r.stdout.decode())
check("filter ==", fl == [hdr, body[1]], fl)
r = run(["filter", "amount", ">", "7", str(f1)])
fl = pyparse(r.stdout.decode())
# compare 1234.50>7, 7>7 false, 0>7 false
check("filter > numeric", fl == [hdr, body[0]], fl)
r = run(["filter", "desc", "contains", "line", str(f1)])
fl = pyparse(r.stdout.decode())
check("filter contains", fl == [hdr, body[1]], fl)

# stats
r = run(["stats", "amount", str(f1)])
vals = []
for row in body:
    try:
        v = float(row[2].strip())
    except ValueError:
        continue
    if math.isfinite(v):
        vals.append(v)
st = r.stdout.decode().strip().splitlines()
print("bcsv stats:", st)
want = f"{len(vals)},{sum(vals)},{min(vals)},{max(vals)},{sum(vals)/len(vals)},{math.sqrt(sum((v-sum(vals)/len(vals))**2 for v in vals)/len(vals))}"
check("stats amount", st[-1] == want, (st, want))

# jobs parity
r1 = run(["count", str(f1)])
r2 = run(["count", "--jobs", "4", str(f1)])
check("--jobs 4 count", r1.stdout == r2.stdout, (r1.stdout, r2.stdout))
r2 = run(["stats", "--jobs", "4", "amount", str(f1)])
check("--jobs 4 stats", r2.stdout.decode().strip().splitlines()[-1] == want, r2.stdout)

# to-tsv
r = run(["to-tsv", str(f1)])
tsv = list(csv.reader(io.StringIO(r.stdout.decode(), newline=""), delimiter="\t", quotechar='"'))
check("to-tsv", tsv == rows, tsv[:2])

# stdin
r = run(["dump", "-"], inp=c1)
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("stdin -", got == rows)

# ---- corpus 2: TSV dialect, semicolon, comment, BOM, ragged, no-headers
c2 = ("id\tlabel\n1\t\"tab\there\"\n2\tplain\n").encode()
f2 = D / "c2.tsv"; f2.write_bytes(c2)
r = run(["--tsv", "dump", str(f2)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("tsv dialect", got == [["id", "label"], ["1", "tab\there"], ["2", "plain"]], got)
r = run(["-d", ";", "dump", str(f2)])
check("bad input (tsv parsed as comma) still exits ok", r.returncode == 0)

c3 = (b"# comment line\nid;val\n1;x\n# another\n2;y\n")
f3 = D / "c3.csv"; f3.write_bytes(c3)
r = run(["-d", ";", "--comment", "#", "dump", str(f3)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("comment + semicolon", got == [["id", "val"], ["1", "x"], ["2", "y"]], got)

c4 = b"\xef\xbb\xbfa,b\n1,2\n"
f4 = D / "c4.csv"; f4.write_bytes(c4)
r = run(["dump", str(f4)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("BOM stripped", got == [["a", "b"], ["1", "2"]], got)
r = run(["--keep-bom", "dump", str(f4)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("keep-bom", got == [["\ufeffa", "b"], ["1", "2"]], got)

c5 = b"a,b,c\n1,2\n3,4,5,6\n"
f5 = D / "c5.csv"; f5.write_bytes(c5)
r = run(["dump", str(f5)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("ragged rows dump == python", got == pyparse(c5.decode()), got)
r = run(["count", str(f5)])
check("ragged count", r.stdout.decode().strip() == "2\t3", r.stdout)

c6 = b"1,2\n3,4\n"
f6 = D / "c6.csv"; f6.write_bytes(c6)
r = run(["--no-headers", "dump", str(f6)])
got = [json.loads(l) for l in r.stdout.decode().splitlines() if l.strip()]
check("no-headers dump", got == [["1", "2"], ["3", "4"]], got)
r = run(["--no-headers", "count", str(f6)])
check("no-headers count", r.stdout.decode().strip().split("\t")[0] == "2", r.stdout)

# empty / header only
f7 = D / "empty.csv"; f7.write_bytes(b"")
r = run(["count", str(f7)])
print("empty count:", repr(r.stdout.decode()), "rc", r.returncode)
f8 = D / "hdr.csv"; f8.write_bytes(b"a,b\n")
r = run(["count", str(f8)])
check("header-only count", r.stdout.decode().strip() == "0\t2", r.stdout)

# strict
c9 = b'a,b\n1,x"y\n'
f9 = D / "c9.csv"; f9.write_bytes(c9)
r = run(["dump", str(f9)]); print("lenient bad quote rc:", r.returncode, r.stdout.decode().strip()[:80])
r = run(["--strict", "dump", str(f9)])
check("strict rejects bare quote", r.returncode == 2, (r.returncode, r.stderr))
c10 = b'a,b\n"x"y,z\n'
f10 = D / "c10.csv"; f10.write_bytes(c10)
r = run(["--strict", "dump", str(f10)])
check("strict rejects text after quote", r.returncode == 2, (r.returncode, r.stderr))

# missing file
r = run(["count", str(D / "nope.csv")])
check("missing file rc 2", r.returncode == 2, r.returncode)

# quoted field with embedded newline in to-json round-trip
r = run(["to-json", str(f1)])
ok = all(isinstance(json.loads(l), dict) for l in r.stdout.decode().splitlines() if l.strip())
check("to-json newline in field valid", ok)

fails = [x for x in results if not x[1]]
print(f"\nSUMMARY: {len(results)-len(fails)}/{len(results)} pass, {len(fails)} fail")
