#!/usr/bin/env python3
"""btoml vs toml-test corpus: decoder conformance is done by the toml-test harness itself;
this probe checks `btoml fmt` round-trips every valid 1.0 document to the same tagged JSON
and is idempotent, plus `fmt --check` agrees."""
import json, subprocess, sys, pathlib, tempfile, os

BTOML = "/home/a3090/blood-build/tools/btoml"
ROOT = pathlib.Path("/tmp/tt/valid")

def run(args, inp=None):
    return subprocess.run([BTOML] + args, input=inp, capture_output=True)

def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))

files = sorted(ROOT.rglob("*.toml"))
stats = {"n": 0, "parse_fail": [], "json_diff": [], "fmt_fail": [], "fmt_diff": [], "fmt_nonidem": [], "check_fail": []}
for f in files:
    stats["n"] += 1
    rel = str(f.relative_to(ROOT))
    exp = json.loads(f.with_suffix(".json").read_text())
    r = run(["--toml", "1.0", "--tagged", str(f)])
    if r.returncode != 0:
        stats["parse_fail"].append(rel); continue
    got = json.loads(r.stdout)
    if canon(got) != canon(exp):
        stats["json_diff"].append(rel)
    rf = run(["fmt", "--toml", "1.0", str(f)])
    if rf.returncode != 0:
        stats["fmt_fail"].append((rel, rf.stderr.decode()[:120])); continue
    out1 = rf.stdout
    rp = run(["--toml", "1.0", "--tagged"], inp=out1)
    if rp.returncode != 0:
        stats["fmt_diff"].append((rel, "reparse failed: " + rp.stderr.decode()[:120])); continue
    try:
        got2 = json.loads(rp.stdout)
    except Exception as e:
        stats["fmt_diff"].append((rel, f"json decode: {e}")); continue
    if canon(got2) != canon(exp):
        stats["fmt_diff"].append((rel, "value changed"))
    with tempfile.NamedTemporaryFile(suffix=".toml", delete=False) as t:
        t.write(out1); p1 = t.name
    rf2 = run(["fmt", "--toml", "1.0", p1])
    if rf2.returncode != 0 or rf2.stdout != out1:
        stats["fmt_nonidem"].append(rel)
    rc = run(["fmt", "--toml", "1.0", "--check", p1])
    if rc.returncode != 0:
        stats["check_fail"].append((rel, rc.returncode))
    os.unlink(p1)

print(f"files={stats['n']} parse_fail={len(stats['parse_fail'])} json_diff={len(stats['json_diff'])} "
      f"fmt_fail={len(stats['fmt_fail'])} fmt_diff={len(stats['fmt_diff'])} "
      f"fmt_nonidem={len(stats['fmt_nonidem'])} check_fail={len(stats['check_fail'])}")
for k in ("parse_fail", "json_diff", "fmt_fail", "fmt_diff", "fmt_nonidem", "check_fail"):
    for v in stats[k][:20]:
        print(f"  {k}: {v}")
