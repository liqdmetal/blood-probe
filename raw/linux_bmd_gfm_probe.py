#!/usr/bin/env python3
"""bmd safe-mode diff triage + GFM spec examples."""
import json, subprocess, pathlib, re, sys

BMD = "/home/a3090/blood-build/tools/bmd"
SPEC = pathlib.Path("/home/a3090/blood-build/ref/corpus/spec-cm.json")
examples = json.loads(SPEC.read_text())

def run(args, md):
    return subprocess.run([BMD] + args, input=md.encode(), capture_output=True)

# --- safe-mode triage: is every safe-mode diff explained by escaping/URL filtering?
safe_diffs = []
for ex in examples:
    r = run(["--commonmark", "--html"], ex["markdown"])
    got = r.stdout.decode("utf-8", "replace")
    if got != ex["html"]:
        safe_diffs.append((ex["example"], ex["section"], ex["markdown"], ex["html"], got))
print(f"safe-mode: examples={len(examples)} same={len(examples)-len(safe_diffs)} diff={len(safe_diffs)}")
raw_rel = [d for d in safe_diffs if d[1] in ("HTML blocks", "Raw HTML")]
other = [d for d in safe_diffs if d[1] not in ("HTML blocks", "Raw HTML")]
print(f"  raw-html sections: {len(raw_rel)}, other sections: {len(other)}")
for d in other:
    print("-" * 50)
    print(f"ex {d[0]} [{d[1]}]")
    print("  md  :", repr(d[2][:160]))
    print("  want:", repr(d[3][:200]))
    print("  got :", repr(d[4][:200]))

# --- GFM spec examples
gfm_path = pathlib.Path("/home/a3090/blood-build/ref/corpus/gfm-spec.txt")
if gfm_path.exists():
    text = gfm_path.read_text()
    pat = re.compile(r"^`{32} example\n(.*?)^\.\n(.*?)^`{32}$", re.M | re.S)
    gfm = pat.findall(text)
    same = 0
    diffs = []
    for i, (md, html) in enumerate(gfm, 1):
        md = md.replace("→", "\t")
        html = html.replace("→", "\t")
        r = run(["--gfm", "--html", "--unsafe-html"], md)
        got = r.stdout.decode("utf-8", "replace")
        if r.returncode == 0 and got == html:
            same += 1
        else:
            diffs.append((i, md, html, got, r.returncode))
    print(f"GFM: examples={len(gfm)} same={same} diff={len(diffs)}")
    from collections import Counter
    for i, md, html, got, rc in diffs[:15]:
        print("-" * 50)
        print(f"gfm #{i} rc={rc}")
        print("  md  :", repr(md[:160]))
        print("  want:", repr(html[:200]))
        print("  got :", repr(got[:200]))
    json.dump([{"i": d[0], "md": d[1], "want": d[2], "got": d[3]} for d in diffs],
              open("/home/a3090/blood-build/ref/bmd-gfm-diffs.json", "w"), indent=1)
else:
    print("no gfm spec")
