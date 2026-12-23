#!/usr/bin/env python3
"""bpm + bbench smoke: sanity of snapshots, filters, JSON, and bbench parity/verify/json."""
import json, os, subprocess, tempfile, pathlib, re

BPM = "/home/a3090/blood-build/tools/bpm"
BBENCH = "/home/a3090/blood-build/tools/bbench"
res = []


def check(name, cond, detail=""):
    res.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(detail)[:400]) if not cond and detail else ""))


def run(cmd, inp=None):
    return subprocess.run(cmd, input=inp, capture_output=True)


# ---------------- bpm
pids_proc = set()
for pid in os.listdir("/proc"):
    if pid.isdigit():
        pids_proc.add(int(pid))

r = run([BPM, "--once", "--sort", "pid"])
check("bpm --once rc", r.returncode == 0, r.stderr[:200])
lines = r.stdout.decode(errors="replace").splitlines()
print("bpm --once first lines:")
for l in lines[:4]:
    print("   ", l)
pids_txt = set()
for l in lines:
    m = re.match(r"\s*(\d+)\b", l)
    if m:
        pids_txt.add(int(m.group(1)))
print(f"bpm text pids={len(pids_txt)} /proc pids={len(pids_proc)} missing_in_bpm={len(pids_proc - pids_txt)} extra={len(pids_txt - pids_proc)}")

r = run([BPM, "--json"])
check("bpm --json rc", r.returncode == 0, r.stderr[:200])
try:
    snap = json.loads(r.stdout)
    js = snap if isinstance(snap, list) else snap.get("processes") or snap.get("procs")
    check("bpm --json parses list", isinstance(js, list) and len(js) > 10, type(js))
    if isinstance(js, list) and js:
        print("json keys:", sorted(js[0].keys()) if isinstance(js[0], dict) else type(js[0]))
        jpids = set(int(p["pid"]) for p in js if isinstance(p, dict) and "pid" in p)
        print(f"json pids={len(jpids)} /proc={len(pids_proc)} missing={len(pids_proc - jpids)} extra={len(jpids - pids_proc)}")
        check("json pids subset /proc", jpids <= pids_proc, sorted(jpids - pids_proc)[:5])
except Exception as e:
    check("bpm --json parses list", False, repr(e))

r = run([BPM, "--json", "--kernel"])
snap2 = json.loads(r.stdout)
js2 = snap2 if isinstance(snap2, list) else snap2.get("processes") or snap2.get("procs")
print(f"with --kernel: count={len(js2)} (default count={len(js)})")

r = run([BPM, "--once", "--sort", "pid", "--reverse"])
check("--reverse rc", r.returncode == 0, r.stderr[:120])
r = run([BPM, "--once", "--filter", "python"])
fil = r.stdout.decode(errors="replace").splitlines()
check("--filter rc", r.returncode == 0, r.stderr[:120])
check("--filter only matches", all("python" in l.lower() for l in fil[1:] if l.strip()), fil[:5])
r = run([BPM, "--once", "--tree"])
check("--tree rc", r.returncode == 0, r.stderr[:120])
r = run([BPM, "--once", "--sort", "mem", "--reverse"])
check("--sort mem rc", r.returncode == 0, r.stderr[:120])
r = run([BPM, "--sort", "bogus"])
check("bad sort rc", r.returncode != 0, (r.returncode, r.stderr[:120]))
r = run([BPM, "--once", "--filter", "zzzz-no-such-process-zzz"])
print("empty filter result rc:", r.returncode, "lines:", len(r.stdout.splitlines()))

# ---------------- bbench
r = run([BBENCH, "--help"])
check("bbench --help rc", r.returncode == 0)

# two identical commands, explicit runs -> parity pass
r = run([BBENCH, "-w", "1", "-r", "4", "--no-verify", "-n", "a", "echo hi", "-n", "b", "echo hi"])
check("bbench 2-cmd rc", r.returncode == 0, (r.returncode, r.stderr[:200]))
out = r.stdout.decode(errors="replace")
print("bbench sample output (first 600 chars):")
print(out[:600])

# verify: mismatched output -> DIFFER + rc 1
r = run([BBENCH, "-w", "1", "-r", "3", "-n", "a", "echo aaa", "-n", "b", "echo bbb"])
print("mismatch rc:", r.returncode)
print(r.stdout.decode(errors="replace")[:800])
check("verify mismatch rc=1", r.returncode == 1, (r.returncode, r.stderr[:200]))

# json export
jd = pathlib.Path(tempfile.mkdtemp(prefix="bbench-"))
jp = jd / "out.json"
r = run([BBENCH, "-w", "1", "-r", "3", "--no-verify", "--json", str(jp), "-n", "a", "echo hi", "-n", "b", "echo hi"])
check("json export rc", r.returncode == 0, (r.returncode, r.stderr[:200]))
if jp.exists():
    j = json.loads(jp.read_text())
    print("json top keys:", sorted(j.keys())[:20])
    print("schema:", j.get("schema"), "version:", j.get("version"))
    check("json has commands", "commands" in j or "results" in j, list(j.keys()))
else:
    check("json export created", False, "no file")

# --compare against saved json
r = run([BBENCH, "-w", "1", "-r", "3", "--no-verify", "--compare", str(jp), "-n", "a", "echo hi", "-n", "b", "echo hi"])
print("--compare rc:", r.returncode)
print(r.stdout.decode(errors="replace")[:500])

# ingest-jsonl
jl = jd / "s.jsonl"
rows = []
for rnd in range(3):
    rows.append(json.dumps({"name": "a", "wall_ns": 1000000 + rnd * 1000, "round": rnd + 1}))
    rows.append(json.dumps({"name": "b", "wall_ns": 900000 + rnd * 1000, "round": rnd + 1}))
jl.write_text("\n".join(rows) + "\n")
r = run([BBENCH, "--no-verify", "--ingest-jsonl", str(jl)])
print("ingest rc:", r.returncode)
print(r.stdout.decode(errors="replace")[:500])
check("ingest rc 0", r.returncode == 0, (r.returncode, r.stderr[:200]))

fails = [x for x in res if not x[1]]
print(f"\nSUMMARY: {len(res)-len(fails)}/{len(res)} pass, {len(fails)} fail")
