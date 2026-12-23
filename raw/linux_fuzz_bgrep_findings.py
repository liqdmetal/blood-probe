#!/usr/bin/env python3
"""Exact-output reproduction table for the two bgrep 0.1.9 findings vs ripgrep 16.0.0.

1. -U (multiline) -o / --json differ when a pattern can match empty or a line terminator.
2. -S (smart case) folds literal-free patterns (\p{Ll}, [[:lower:]], \P{Ll}) and
   treats uppercase Unicode property names as uppercase literals (foo\p{Lu}).
Run: python3 linux_fuzz_bgrep_findings.py
"""
import subprocess, json

RG = "/home/a3090/blood-build/ref/rg"
BG = "/home/a3090/blood-build/tools/bgrep"


def run(tool, args, inp):
    r = subprocess.run([tool, "--no-config", "--color", "never"] + args, input=inp, capture_output=True)
    return r.returncode, r.stdout


def show(tag, a, b):
    status = "SAME" if a == b else "DIFF"
    print(f"[{status}] {tag}")
    if status == "DIFF":
        print(f"    rg   rc={a[0]} out={a[1]!r}")
        print(f"    bgrep rc={b[0]} out={b[1]!r}")


def json_records(out):
    recs = []
    for line in out.decode("utf-8", "replace").splitlines():
        if line.startswith('{"type":"match"'):
            d = json.loads(line)["data"]
            recs.append((d["line_number"], d["lines"]["text"], [(s["start"], s["end"]) for s in d["submatches"]]))
    return recs


print("=== 1. -U multiline: -o and --json on input 'ab\\ncd\\n' ===")
T2 = b"ab\ncd\n"
PLAIN_CASES = [
    (["-U", "-o"], r"\W*"),
    (["-U", "-o"], r"\s*"),
    (["-U", "-o"], r"$"),
    (["-U", "-o"], r"(\W)*$"),
    (["-U", "-o"], r"[^ab]*"),
    (["-U", "-o"], r"\ncd|"),
    (["-U", "-o"], r"b\n|"),
    (["-U", "-o"], r"[^cd]*"),
    (["-U", "-o"], r"x*"),
    (["-U", "-o"], r"b|x*"),
    (["-U", "-o"], r"\w+\n|x*"),
    (["-U", "-c"], r"\W*"),
    (["-U", "--count-matches"], r"\W*"),
]
for fl, p in PLAIN_CASES:
    show(f"flags={' '.join(fl)}  pat={p!r}", run(RG, fl + ["--", p], T2), run(BG, fl + ["--", p], T2))

JSON_CASES = [(["-U", "--json"], r"\W*"), (["-U", "--json"], r"\s*"), (["-U", "--json"], r"\w+\n|x*"),
              (["-U", "--json"], r"b\n|")]
for fl, p in JSON_CASES:
    a, b = run(RG, fl + ["--", p], T2), run(BG, fl + ["--", p], T2)
    print(f"[{'SAME' if json_records(a[1]) == json_records(b[1]) else 'DIFF'}] --json pat={p!r}")
    print("    rg   :", json_records(a[1]))
    print("    bgrep:", json_records(b[1]))

print()
print("=== 2. -S smart case on input 'fooA\\nFOOA\\nfooa\\nFOOa\\nabc\\nABC\\n' ===")
SC = b"fooA\nFOOA\nfooa\nFOOa\nabc\nABC\n"
for p in [r"\p{Ll}", r"\p{Lowercase}", r"\P{Ll}", r"[[:lower:]]", r"[\p{Ll}]", r"foo\p{Lu}",
          r"foo[[:lower:]]", r"foo\p{Ll}", r"[a-z]", r"\p{Lu}", r"[[:upper:]]", r"(?i)[\p{Lu}]"]:
    show(f"-S {p!r}", run(RG, ["-S", "--", p], SC), run(BG, ["-S", "--", p], SC))
