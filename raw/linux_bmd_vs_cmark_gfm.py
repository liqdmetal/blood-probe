#!/usr/bin/env python3
"""bmd --gfm --html --unsafe-html vs cmark-gfm (autolink,table,strikethrough,tagfilter,tasklist, --unsafe)
on the CommonMark 0.31.2 corpus (652) and the GFM 0.29 spec corpus (648)."""
import json, subprocess, pathlib, re

BMD = "/home/a3090/blood-build/tools/bmd"
CMARK = "/home/a3090/blood-build/ref/cmark-gfm"
EXTS = ["-e", "autolink", "-e", "table", "-e", "strikethrough", "-e", "tagfilter", "-e", "tasklist"]
CM = pathlib.Path("/home/a3090/blood-build/ref/corpus/spec-cm.json")
GFM = pathlib.Path("/home/a3090/blood-build/ref/corpus/gfm-spec.txt")


def bmd(md):
    r = subprocess.run([BMD, "--gfm", "--html", "--unsafe-html"], input=md.encode(), capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else f"<rc={r.returncode}>"


def cmark(md):
    r = subprocess.run([CMARK, "--unsafe"] + EXTS, input=md.encode(), capture_output=True)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else f"<rc={r.returncode}>"


cases = [("cm#" + str(e["example"]), e["markdown"]) for e in json.loads(CM.read_text())]
text = GFM.read_text()
pat = re.compile(r"^`{32} example[^\n]*\n(.*?)^\.\n(.*?)^`{32}$", re.M | re.S)
gfm = pat.findall(text)
for i, (md, _) in enumerate(gfm, 1):
    cases.append(("gfm#" + str(i), md.replace("→", "\t")))

same = 0
diffs = []
for name, md in cases:
    a = bmd(md)
    b = cmark(md)
    if a == b:
        same += 1
    else:
        diffs.append((name, md, b, a))
print(f"cases={len(cases)} same={same} diff={len(diffs)}")
for name, md, c, b in diffs[:30]:
    print("=" * 60)
    print(name)
    print("md    :", repr(md[:200]))
    print("cmark :", repr(c[:260]))
    print("bmd   :", repr(b[:260]))
json.dump([{"name": d[0], "md": d[1], "cmark": d[2], "bmd": d[3]} for d in diffs],
          open("/home/a3090/blood-build/ref/bmd-vs-cmark-gfm.json", "w"), indent=1)
