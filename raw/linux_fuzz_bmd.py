#!/usr/bin/env python3
"""Random markdown differential fuzz: bmd --gfm vs cmark-gfm (GFM extensions, --unsafe)."""
import random, subprocess, sys, re
from collections import Counter

BMD = "/home/a3090/blood-build/tools/bmd"
CMARK = "/home/a3090/blood-build/ref/cmark-gfm"
CMARGS = [CMARK, "--unsafe", "-e", "autolink", "-e", "table", "-e", "strikethrough", "-e", "tagfilter", "-e", "tasklist"]
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 3
N = int(sys.argv[2]) if len(sys.argv) > 2 else 500
random.seed(seed)

words = ["alpha", "beta", "gamma", "foo", "bar", "x", "y", "1", "2", "42", "hello", "world", "café", "Straße",
         "αβγ", "中文", "x_y", "a.b"]
urls = ["http://a.b/c", "/rel", "x.png", "https://e.x?q=1&r=2", "mailto:a@b.c", "<sp ace>", ""]


def inl():
    r = random.random()
    if r < 0.18: return random.choice(words)
    if r < 0.26: return "*" + random.choice(words) + "*"
    if r < 0.32: return "**" + random.choice(words) + "**"
    if r < 0.37: return "_" + random.choice(words) + "_"
    if r < 0.44: return "`" + random.choice(words) + "`"
    if r < 0.47: return "`` " + random.choice(words) + " ``"
    if r < 0.52: return "~~" + random.choice(words) + "~~"
    if r < 0.58: return "[" + random.choice(words) + "](" + random.choice(urls) + ")"
    if r < 0.61: return "![" + random.choice(words) + "](" + random.choice(urls) + ")"
    if r < 0.65: return "<https://a.b/" + random.choice(words) + ">"
    if r < 0.67: return "<foo@bar.example>"
    if r < 0.72: return "https://x.y/" + random.choice(words)
    if r < 0.75: return "www." + random.choice(["a.b", "ex.org", "x"])
    if r < 0.79: return random.choice(["a@b.cd", "user+tag@ex.co", "foo\\+@bar.example.com", "a\\_b@c.de"])
    if r < 0.82: return "&amp;"
    if r < 0.86: return "&" + random.choice(["copy", "nbsp", "ouml", "x", "#65", "#x41", "#87654321", "#0", "#x110000"]) + ";"
    if r < 0.89: return "\\" + random.choice(list("*_`[]()<>!#\\&~"))
    if r < 0.93: return "<" + random.choice(["span", "b", "i", "div", "script", "style", "textarea", "!-- c --", 'a href="x"', "br/"]) + ">"
    if r < 0.95: return "<!-- " + random.choice(words) + " -->"
    if r < 0.97: return "  \n"
    if r < 0.98: return "\\\n"
    return "| a | b |"


def blk():
    r = random.random()
    if r < 0.34: return " ".join(inl() for _ in range(random.randint(1, 5)))
    if r < 0.44: return "#" * random.randint(1, 6) + " " + " ".join(inl() for _ in range(random.randint(1, 3)))
    if r < 0.52: return "- " + inl()
    if r < 0.58: return "1. " + inl()
    if r < 0.63: return "- [" + random.choice([" ", "x"]) + "] " + random.choice(words)
    if r < 0.70: return "> " + inl()
    if r < 0.76: return "```" + random.choice(["", "py", "txt"]) + "\n" + random.choice(words) + "\n```"
    if r < 0.80: return "    " + random.choice(words)
    if r < 0.84: return "---"
    if r < 0.90: return "| a | b |\n|---|---|\n| " + random.choice(words) + " | " + random.choice(words) + " |"
    if r < 0.94: return "<div>\n" + random.choice(words) + "\n</div>"
    if r < 0.97: return "<script>\n" + random.choice(words) + "\n</script>"
    if r < 0.99: return "<style>" + random.choice(words) + "</style>"
    return ""


def bmdsrc(md):
    r = subprocess.run([BMD, "--gfm", "--html", "--unsafe-html"], input=md.encode(), capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def cmsrc(md):
    r = subprocess.run(CMARGS, input=md.encode(), capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def classify(md, c, b):
    if c == b:
        return None
    # checkbox serialization (attribute order / self-closing)
    if 'type="checkbox"' in c and 'type="checkbox"' in b:
        return "checkbox-serialization"
    # out-of-range numeric character reference (CM 0.29 vs 0.31)
    if re.search(r"&#(87654321|0|x110000);", md) and ("\ufffd" in c or "\ufffd" in b):
        return "entity-range-0.31-vs-0.29"
    # unicode punctuation emphasis flanking (0.31 punctuation definition)
    if any(ch in md for ch in "£€") and ("<em>" in c) != ("<em>" in b):
        return "unicode-punct-emphasis-0.31-vs-0.29"
    # backslash escape inside an autolink candidate
    if re.search(r"\\[_+*]", md):
        return "backslash-escape-in-candidate"
    # www.<single-label> (cmark-gfm links, bmd requires a second dot)
    if re.search(r"www\.[A-Za-z0-9_-]+(?![A-Za-z0-9_.-])", md):
        return "www-single-label"
    # extended autolink after a non-spec punctuation boundary or '<'
    if re.search(r"[<|,;:/={}\"']https?://", md):
        return "punct-boundary-or-lt"
    if "&lt;" in c and "&lt;" in b and ("href" in c) != ("href" in b):
        return "autolink-other"
    return "UNKNOWN"


counts = Counter()
examples = {}
for i in range(N):
    nb = random.randint(1, 5)
    md = "\n\n".join(blk() for _ in range(nb)) + "\n"
    crc, c = cmsrc(md)
    brc, b = bmdsrc(md)
    if crc == brc and c == b:
        counts["same"] += 1
        continue
    cls = classify(md, c, b) or "rc-diff"
    if crc != brc and c == b:
        cls = f"rc-only cm={crc} bmd={brc}"
    counts[cls] += 1
    examples.setdefault(cls, []).append((md, c, b))

print(f"seed={seed} docs={N}")
for k, v in counts.most_common():
    print(f"  {v:5d}  {k}")
for k in examples:
    if k == "same" or k == "checkbox-serialization":
        md, c, b = examples[k][0]
        print("=" * 50)
        print(f"[{k}] sample md={md[:200]!r}")
        print(f"  cm : {c[:300]!r}")
        print(f"  bmd: {b[:300]!r}")
    else:
        for md, c, b in examples[k][:6]:
            print("=" * 50)
            print(f"[{k}] md={md[:260]!r}")
            print(f"  cm : {c[:320]!r}")
            print(f"  bmd: {b[:320]!r}")
