#!/usr/bin/env python3
"""bbat 0.1.0 vs bat 0.26.1: non-ANSI display semantics, line ranges, styles, detection."""
import subprocess, tempfile, pathlib, os, re

BBAT = "/home/a3090/blood-build/tools/bbat"
BAT = "/home/a3090/blood-build/ref/bat/bat"
D = pathlib.Path(tempfile.mkdtemp(prefix="bbat-"))
res = []


def check(name, cond, detail=""):
    res.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(detail)[:500]) if not cond and detail else ""))


def run(exe, args, inp=None, cwd=None):
    return subprocess.run([exe] + args, input=inp, capture_output=True, cwd=cwd)


txt = D / "a.txt"
txt.write_text("line one\nline two\n\n\n\nline six\ttab\n\nlast line")
py = D / "m.py"
py.write_text("def f(x):\n    return x + 1\n\nprint(f(2))\n")
js = D / "x.js"
js.write_text("const a = 1;\n// comment\n")
binf = D / "b.bin"
binf.write_bytes(bytes(range(256)) * 4)
crlf = D / "crlf.txt"
crlf.write_bytes(b"one\r\ntwo\r\n")

BASE = ["--color=never", "--paging=never", "--decorations=never"]


def cmp(name, bat_args, bbat_args, inp=None):
    a = run(BAT, BASE + bat_args, inp)
    b = run(BBAT, ["--color=never", "--paging=never", "--decorations=never"] + bbat_args, inp)
    ok = a.returncode == b.returncode and a.stdout == b.stdout
    check(name, ok, f"rc bat={a.returncode} bbat={b.returncode}\nbat={a.stdout[:300]!r}\nbbat={b.stdout[:300]!r}\nbat_err={a.stderr[:120]!r} bbat_err={b.stderr[:120]!r}")


cmp("default piped a.txt", [], [str(txt)])
cmp("default piped m.py", [], [str(py)])
cmp("default piped x.js", [], [str(js)])
cmp("-n a.txt", ["-n", str(txt)], ["-n", str(txt)])
cmp("-n m.py", ["-n", str(py)], ["-n", str(py)])
cmp("--style=numbers a.txt", ["--style=numbers", str(txt)], ["--style=numbers", str(txt)])
cmp("-p a.txt", ["-p", str(txt)], ["-p", str(txt)])
cmp("--style=plain a.txt", ["--style=plain", str(txt)], ["--style=plain", str(txt)])
cmp("multiple files default", [str(txt), str(py)], [str(txt), str(py)])
cmp("multiple files -n", ["-n", str(txt), str(py)], ["-n", str(txt), str(py)])
cmp("--style=header-filename a.txt", ["--style=header-filename", str(txt)], ["--style=header-filename", str(txt)])
cmp("range 2:4", ["-r", "2:4", "--style=plain", str(txt)], ["-r", "2:4", "--style=plain", str(txt)])
cmp("range 3:", ["-r", "3:", "--style=plain", str(txt)], ["-r", "3:", "--style=plain", str(txt)])
cmp("range :2", ["-r", ":2", "--style=plain", str(txt)], ["-r", ":2", "--style=plain", str(txt)])
cmp("range 2:+2", ["-r", "2:+2", "--style=plain", str(txt)], ["-r", "2:+2", "--style=plain", str(txt)])
cmp("range 99:100", ["-r", "99:100", "--style=plain", str(txt)], ["-r", "99:100", "--style=plain", str(txt)])
cmp("-s squeeze blank", ["-s", "--style=plain", str(txt)], ["-s", "--style=plain", str(txt)])
cmp("-A show-all", ["-A", "--style=plain", str(txt)], ["-A", "--style=plain", str(txt)])
cmp("-A --tabs 4", ["-A", "--tabs", "4", "--style=plain", str(txt)], ["-A", "--tabs", "4", "--style=plain", str(txt)])
cmp("-A --nonprintable-notation=caret", ["-A", "--nonprintable-notation=caret", "--style=plain", str(txt)],
    ["-A", "--nonprintable-notation", "caret", "--style=plain", str(txt)])
cmp("crlf file", ["--style=plain", str(crlf)], ["--style=plain", str(crlf)])
cmp("stdin default", ["--style=plain"], ["--style=plain"], inp=b"hello\nworld\n")
cmp("stdin -n", ["-n"], ["-n"], inp=b"hello\nworld\n")
cmp("stdin -", ["-n", "-"], ["-n", "-"], inp=b"a\nb\n")
cmp("wrap never --terminal-width 10", ["--wrap=never", "--terminal-width=10", "--style=plain", str(txt)],
    ["--wrap", "never", "--terminal-width", "10", "--style=plain", str(txt)])
cmp("-S chop --terminal-width 10", ["-S", "--terminal-width=10", "--style=plain", str(txt)],
    ["-S", "--terminal-width", "10", "--style=plain", str(txt)])
cmp("char wrap width 12", ["--terminal-width=12", "--style=plain", str(txt)],
    ["--terminal-width", "12", "--style=plain", str(txt)])

# errors / codes
for label, args in [("missing file", [str(D / "nope.txt")]),
                    ("bad line range", ["-r", "abc", str(txt)]),
                    ("bad language", ["-l", "nosuchlang", str(txt)])]:
    a = run(BAT, BASE + args)
    b = run(BBAT, ["--color=never", "--paging=never", "--decorations=never"] + args)
    check(f"rc {label}: bat={a.returncode} bbat={b.returncode}", a.returncode == b.returncode,
          f"bat_err={a.stderr[:150]!r} bbat_err={b.stderr[:150]!r}")

# binary file
a = run(BAT, BASE + ["--style=plain", str(binf)])
b = run(BBAT, ["--color=never", "--paging=never", "--decorations=never", "--style=plain", str(binf)])
print(f"binary: bat rc={a.returncode} out={len(a.stdout)}B err={a.stderr[:100]!r} | bbat rc={b.returncode} out={len(b.stdout)}B err={b.stderr[:100]!r}")
check("binary rc", a.returncode == b.returncode, (a.returncode, b.returncode))

# language lists
a = run(BAT, ["-L"]); b = run(BBAT, ["-L"])
la = set(l.split(":")[0].strip() for l in a.stdout.decode().splitlines() if l.strip())
lb = set(l.split(":")[0].strip() for l in b.stdout.decode().splitlines() if l.strip())
print(f"languages: bat={len(la)} bbat={len(lb)} common={len(la & lb)} bat-only={sorted(la - lb)[:8]} bbat-only={sorted(lb - la)[:8]}")
check("bbat languages subset of bat", lb <= la, sorted(lb - la)[:10])

# themed ANSI output smoke
a = run(BAT, ["--color=always", "--paging=never", "--style=plain", "--theme=Monokai Extended", str(py)])
b = run(BBAT, ["--color=always", "--paging=never", "--style=plain", "--theme=Monokai Extended", str(py)])
print(f"ANSI m.py: bat rc={a.returncode} {len(a.stdout)}B has_esc={b'\\x1b[' in a.stdout} | bbat rc={b.returncode} {len(b.stdout)}B has_esc={b'\\x1b[' in b.stdout} themed_like={a.stdout == b.stdout}")
check("ANSI colored bbat", b.returncode == 0 and b"\x1b[" in b.stdout)

# language detection: force syntax colored on the py file with -l and without
b = run(BBAT, ["--color=always", "--paging=never", "--style=plain", str(py)])
check("auto-detect py colored", b"\x1b[" in b.stdout)
b = run(BBAT, ["--color=always", "--paging=never", "--style=plain", "--file-name", "x.txt", str(py)])
print("file-name override colored:", b"\x1b[" in b.stdout)

# git diff marks
import shutil
repo = D / "repo"; repo.mkdir()
if shutil.which("git") is None:
    print("no git on box: skipping --diff test")
else:
    subprocess.run(["git", "init", "-q"], cwd=repo)
    subprocess.run(["git", "config", "user.email", "t@t"], cwd=repo)
    subprocess.run(["git", "config", "user.name", "t"], cwd=repo)
    (repo / "f.py").write_text("a = 1\nb = 2\nc = 3\n")
    subprocess.run(["git", "add", "f.py"], cwd=repo)
    subprocess.run(["git", "commit", "-qm", "i"], cwd=repo)
    (repo / "f.py").write_text("a = 1\nb = 22\nd = 4\nc = 3\n")
    a = run(BAT, ["--color=never", "--paging=never", "--style=plain", "--diff", "f.py"], cwd=repo)
    b = run(BBAT, ["--color=never", "--paging=never", "--style=plain", "-d", "f.py"], cwd=repo)
    print(f"git --diff: bat rc={a.returncode} out={a.stdout!r} | bbat rc={b.returncode} out={b.stdout!r}")

fails = [x for x in res if not x[1]]
print(f"\nSUMMARY: {len(res)-len(fails)}/{len(res)} pass, {len(fails)} fail")
