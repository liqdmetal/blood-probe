#!/usr/bin/env python3
"""Compare bmd --commonmark against real cmark 0.31.2 binary: spec corpus + list-looseness corner cases."""
import json, subprocess, sys

BMD = "/home/a3090/blood-build/tools/bmd"
CMARK = "/home/a3090/blood-build/ref/cmark-0.31.2"
CMARKS = "/home/a3090/blood-build/ref/cmark-gfm"


def bmd(md, mode="--commonmark"):
    return subprocess.run([BMD, mode, "--html", "--unsafe-html"], input=md if isinstance(md, bytes) else md.encode(), capture_output=True).stdout


def cmark(md):
    return subprocess.run([CMARK, "--unsafe"], input=md if isinstance(md, bytes) else md.encode(), capture_output=True).stdout


spec = json.load(open("/home/a3090/blood-build/ref/corpus/spec-cm.json"))
same = diff = 0
diffs = []
for ex in spec:
    md, want = ex["markdown"], ex["html"]
    got = bmd(md)
    if got.decode() == want:
        same += 1
    else:
        diff += 1
        diffs.append((ex["example"], md, want, got.decode()))
print(f"spec.json 0.31.2: bmd==spec {same}, diff {diff} of {len(spec)}")
for d in diffs[:5]:
    print("  ex", d[0], repr(d[1][:80]))

# bmd vs cmark binary over the same corpus
same = diff = 0
b_only = []
for ex in spec:
    md = ex["markdown"]
    a, b = cmark(md), bmd(md)
    if a == b:
        same += 1
    else:
        diff += 1
        b_only.append((ex["example"], md, a, b))
print(f"bmd --commonmark vs cmark 0.31.2 binary: same {same}, diff {diff} of {len(spec)}")
for d in b_only[:10]:
    print("=" * 50)
    print("ex", d[0], "md", repr(d[1][:120]))
    print("  cmark:", repr(d[2][:200]))
    print("  bmd  :", repr(d[3][:200]))

print()
print("=== looseness battery (--commonmark) ===")
docs = [
    b"1. <style>\n\n1. bar\n",
    b"1. <pre>\n\n1. bar\n",
    b"1. <script>\n\n1. bar\n",
    b"- <style>\n\n- bar\n",
    b"1. <style>\nfoo\n\n1. bar\n",
    b"1. <style>x</style>\n\n1. bar\n",
    b"1. <!-- c -->\n\n1. bar\n",
    b"1. <div>\n\n1. bar\n",
    b"1. <style>\n\n1. bar\n\n1. baz\n",
    b"1. <style>\n\n1. bar\n\n1. baz\n\n1. qux\n",
    b"- <style>\n\n- bar\n\n- baz\n",
    b"1. a\n2. <style>\n\n3. bar\n",
    b"1. <style>\n\n   bar\n\n2. baz\n",
    b"1. <!---->\n\n1. bar\n",
    b"1. <?php\n\n1. bar\n",
    b"1. <![CDATA[\n\n1. bar\n",
    b"1. <style\n\n1. bar\n",
]
for d in docs:
    a, b = cmark(d), bmd(d)
    print(("SAME" if a == b else "DIFF"), repr(d))
    if a != b:
        print("   cmark:", repr(a))
        print("   bmd  :", repr(b))
