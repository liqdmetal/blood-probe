#!/usr/bin/env python3
"""Ignore-file semantics probe for bgrep vs rg and bfd vs fd inside a git repo."""
import os, subprocess

ROOT = os.path.expanduser("~/blood-build")
GIT = os.path.join(ROOT, "gitrepo")
TOOLS = os.path.join(ROOT, "tools")
REF = os.path.join(ROOT, "ref")
ENV = dict(os.environ, LC_ALL="C.UTF-8", LANG="C.UTF-8", TZ="UTC", HOME="/tmp/nohome", GIT_CONFIG_GLOBAL="/dev/null")

def setup():
    subprocess.run(["rm", "-rf", GIT], check=True)
    subprocess.run(["cp", "-a", os.path.join(ROOT, "pl"), GIT], check=True)
    if os.path.exists(os.path.join(GIT, "gitrepo")):
        pass
    os.makedirs(os.path.join(GIT, ".git/info"), exist_ok=True)
    open(os.path.join(GIT, ".git/info/exclude"), "w").write("# repo marker\n")
    open(os.path.join(GIT, "src/.gitignore"), "w").write("*.log\n")
    open(os.path.join(GIT, ".ignore"), "w").write("*.bin\n")
    open(os.path.join(GIT, ".rgignore"), "w").write("hard2.txt\n")
    open(os.path.join(GIT, ".fdignore"), "w").write("x.tmp\n")
    os.makedirs(os.path.join(GIT, "node_modules/pkg"), exist_ok=True)
    open(os.path.join(GIT, "node_modules/pkg/x.txt"), "w").write("needle nm\n")
    os.makedirs(os.path.join(GIT, "src/sub/ignored_dir"), exist_ok=True)
    open(os.path.join(GIT, "src/sub/.gitignore"), "w").write("ignored_dir/\n")
    open(os.path.join(GIT, "src/sub/ignored_dir/y.txt"), "w").write("needle ig\n")

def run(binpath, args, cwd=None, stdin=b""):
    p = subprocess.run([binpath] + args, cwd=cwd or GIT, input=stdin, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, env=ENV, timeout=20)
    return p.returncode, p.stdout, p.stderr

def cmp(tool, ours, ref, cases, sort_out=True, cwdsub=None):
    diffs = 0
    for args, stdin in cases:
        r_rc, r_out, r_err = run(ref, args, stdin=stdin)
        o_rc, o_out, o_err = run(ours, args, stdin=stdin)
        if sort_out:
            r_c = chr(10).join(sorted(r_out.decode("latin1").split(chr(10))))
            o_c = chr(10).join(sorted(o_out.decode("latin1").split(chr(10))))
            same = r_rc == o_rc and r_c == o_c
        else:
            same = r_rc == o_rc and r_out == o_out
        if not same:
            diffs += 1
            print("DIFF %s %s" % (tool, args))
            print("   ref rc=%d out=%r err=%r" % (r_rc, r_out[:260], r_err[:100]))
            print("   our rc=%d out=%r err=%r" % (o_rc, o_out[:260], o_err[:100]))
    print("== %s: %d/%d same" % (tool, len(cases) - diffs, len(cases)))

setup()
BG = cases_bg = [
    (["needle"], b""),
    (["-l", "needle"], b""),
    (["--files"], b""),
    (["--files", "--no-ignore"], b""),
    (["--files", "--no-ignore-vcs"], b""),
    (["--files", "--hidden"], b""),
    (["--files", "--no-ignore", "--hidden"], b""),
    (["--files", "--no-ignore-dot"], b""),
    (["--files", "--no-ignore-parent"], b""),
    (["--files", "src/sub"], b""),
    (["alpha", "src"], b""),
    (["needle", "node_modules"], b""),
    (["needle", "-g", "*.txt"], b""),
    (["--files", "--iglob", "*.TXT"], b""),
]
cmp("bgrep", os.path.join(TOOLS, "bgrep"), os.path.join(REF, "rg"), BG)

BF = [
    (["-e", "txt"], b""),
    (["-I", "-e", "txt"], b""),
    (["-I", "-H", "-e", "txt"], b""),
    (["-I", "--no-ignore-vcs", "-e", "txt"], b""),
    (["-I", "-t", "f"], b""),
    (["-I", "needle"], b""),
    (["-I", "--no-ignore", "needle"], b""),
    (["-I", "--no-ignore", "-H"], b""),
    (["-I", "--no-ignore", "--no-ignore-vcs"], b""),
    (["-I", "-t", "f", "src/sub"], b""),
    (["-I", "-t", "f", "src/sub/"], b""),
    (["-I", "-g", "*.txt"], b""),
    (["-I", "--changed-within", "10y"], b""),
]
cmp("bfd", os.path.join(TOOLS, "bfd"), os.path.join(REF, "fd"), BF)
