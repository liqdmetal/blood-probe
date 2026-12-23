#!/usr/bin/env python3
"""Check non-'-o'/non-json multiline output for the -U finding repro patterns."""
import subprocess

RG = "/home/a3090/blood-build/ref/rg"
BG = "/home/a3090/blood-build/tools/bgrep"
T2 = b"ab\ncd\n"
pats = [r"\W*", r"\s*", r"\w+\n|x*", r"b\n|", r"[^cd]*", r"$", r"x*"]


def run(tool, args, inp):
    r = subprocess.run([tool, "--no-config", "--color", "never"] + args, input=inp, capture_output=True)
    return r.returncode, r.stdout


for p in pats:
    for fl in [[], ["-n"], ["--vimgrep"], ["-o", "-b"], ["-c", "-n"], ["-l"]]:
        a = run(RG, ["-U"] + fl + ["--", p], T2)
        b = run(BG, ["-U"] + fl + ["--", p], T2)
        print(("SAME" if a == b else "DIFF"), f"flags={fl} pat={p!r}", "" if a == b else f"rg={a} bgrep={b}")
