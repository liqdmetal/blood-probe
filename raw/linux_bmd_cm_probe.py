#!/usr/bin/env python3
"""bmd --commonmark --html vs CommonMark 0.31.2 spec.json (652 examples)."""
import json, subprocess, sys, pathlib, difflib

BMD = "/home/a3090/blood-build/tools/bmd"
SPEC = pathlib.Path("/home/a3090/blood-build/ref/corpus/spec-cm.json")
examples = json.loads(SPEC.read_text())
same = 0
diffs = []
for ex in examples:
    md = ex["markdown"]
    want = ex["html"]
    r = subprocess.run([BMD, "--commonmark", "--html", "--unsafe-html"], input=md.encode(), capture_output=True)
    got = r.stdout.decode("utf-8", "replace")
    if r.returncode != 0:
        diffs.append((ex["example"], ex["section"], f"rc={r.returncode} {r.stderr.decode()[:80]}", md, want, got))
        continue
    if got == want:
        same += 1
    else:
        diffs.append((ex["example"], ex["section"], "html diff", md, want, got))
print(f"examples={len(examples)} same={same} diff={len(diffs)}")
from collections import Counter
c = Counter(d[1] for d in diffs)
for sec, n in c.most_common():
    print(f"  {n:3d}  {sec}")
with open("/home/a3090/blood-build/ref/bmd-cm-diffs.json", "w") as fh:
    json.dump([{"example": d[0], "section": d[1], "why": d[2], "markdown": d[3], "want": d[4], "got": d[5]} for d in diffs], fh, indent=1)
for d in diffs[:12]:
    print("=" * 60)
    print(f"example {d[0]} [{d[1]}] {d[2]}")
    print("md:", repr(d[3][:200]))
    print("want:", repr(d[4][:300]))
    print("got: ", repr(d[5][:300]))
