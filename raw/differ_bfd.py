import os, shutil, subprocess, sys

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BFD = os.path.join(TOOLS, "bin-bfd", "bfd.exe")
FD = os.path.join(TOOLS, "bin-fd", "fd-v10.5.2-x86_64-pc-windows-msvc", "fd.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\bfd-differ"
if os.path.exists(BASE):
    shutil.rmtree(BASE)
os.makedirs(BASE)

FILES = {
    "a.txt": "alpha\n", "b.md": "# title\n", "c.rs": "fn main() {}\n", "d.py": "print(1)\n",
    "Upper.TXT": "UP\n", "spaces in name.txt": "sp\n", "noext": "x\n",
    ".hidden.txt": "h\n", ".hiddendir/x.txt": "hx\n",
    "sub/a.txt": "sa\n", "sub/e.md": "se\n", "sub/deep/f.txt": "f\n", "sub/deep/g.log": "g\n",
    "ignored.log": "ig\n", "ignored_dir/x.txt": "ix\n",
    ".gitignore": "ignored.log\nignored_dir/\n",
    ".ignore": "*.log\n",
    ".fdignore": "c.rs\n",
    "@weird@.txt": "w\n", "unicode_caf\u00e9.txt": "c\n", "UPPER.MD": "um\n",
}
for rel, content in FILES.items():
    p = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(p) or BASE, exist_ok=True)
    open(p, "w", encoding="utf-8", newline="\n").write(content)
# make it a git repo marker so fd applies gitignore; need real repo? fd requires git repo detection (.git dir)
os.makedirs(os.path.join(BASE, ".git"), exist_ok=True)

def run(exe, args):
    p = subprocess.run([exe] + args, cwd=BASE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    out = p.stdout.replace(b"\r\n", b"\n")
    return p.returncode, out, p.stderr.replace(b"\r\n", b"\n")

def norm(b):
    lines = []
    for ln in b.split(b"\n"):
        if ln == b"":
            continue
        s = ln.replace(b"\\", b"/")
        if s.startswith(b"./"):
            s = s[2:]
        lines.append(s)
    return sorted(lines)

cases = [
    ("no_pattern", ["", "."]),
    ("empty_pattern", ["''", "."]),
    ("txt", ["txt", "."]),
    ("md", ["md", "."]),
    ("ext_md", ["-e", "md", "", "."]),
    ("ext_two", ["-e", "md", "-e", "txt", "", "."]),
    ("type_file", ["-t", "f", "", "."]),
    ("type_dir", ["-t", "d", "", "."]),
    ("type_empty", ["-t", "e", "", "."]),
    ("depth1", ["-d", "1", "", "."]),
    ("depth2", ["-d", "2", "", "."]),
    ("min_depth", ["--min-depth", "2", "", "."]),
    ("exact_depth", ["--exact-depth", "1", "", "."]),
    ("hidden", ["-H", "", "."]),
    ("no_ignore", ["-I", "", "."]),
    ("no_ignore_vcs", ["--no-ignore-vcs", "", "."]),
    ("unrestricted", ["-u", "", "."]),
    ("exclude_glob", ["-E", "*.txt", "", "."]),
    ("exclude_two", ["-E", "*.txt", "-E", "sub", "", "."]),
    ("fixed_txt", ["-F", "txt", "."]),
    ("glob", ["-g", "*.txt", "."]),
    ("ignore_case", ["-i", "upper", "."]),
    ("case_smart_lower", ["upper", "."]),
    ("case_smart_upper", ["Upper", "."]),
    ("case_sensitive", ["-s", "TXT", "."]),
    ("full_path", ["-p", "sub/deep", "."]),
    ("full_path_re", ["-p", "sub.*f", "."]),
    ("and", ["--and", "txt", "-e", "txt", "", "."]),
    ("size_gt0", ["-S", "+1b", "", "."]),
    ("size_lt1000", ["-S", "-1k", "", "."]),
    ("max_results", ["--max-results", "3", "", "."]),
    ("first_one", ["-1", "", "."]),
    ("print0", ["-0", "", "."]),
    ("absolute", ["-a", "", "."]),
    ("base_dir", ["--base-directory", ".", "", "."]),
    ("quiet", ["-q", "a.txt", "."]),
    ("exec", ["-x", "echo", "", "b.md"]),
    ("glob_case", ["-g", "*.TXT", "."]),
    ("regex_group", ["(txt|md)$", "."]),
    ("regex_unicode", ["caf\u00e9", "."]),
    ("regex_unicode_i", ["-i", "CAF\u00c9", "."]),
    ("regex_unicode_class", ["\\p{L}", "."]),
    ("dot_star", [".*", "."]),
    ("anchor", ["^a", "."]),
    ("dollar_anchor", ["txt$", "."]),
    ("path_arg", ["txt", "sub"]),
    ("no_ext", ["-e", "", "", "."]),
    ("target_exists_hidden", ["-H", "-I", "", "."]),
]
mis = 0
for name, args in cases:
    if name == "empty_pattern":
        args = [".", "."]
    rb, ob, eb = run(BFD, args)
    rr, orr, er = run(FD, args)
    nb, nr = norm(ob), norm(orr)
    same = nb == nr and rb == rr
    if not same:
        mis += 1
        sb, sr = set(nb), set(nr)
        print(f"DIFF {name:20s} rc={rb}/{rr}")
        if sb != sr:
            print("   only bfd:", sorted(sb - sr)[:8])
            print("   only fd :", sorted(sr - sb)[:8])
        else:
            print("   same set, order/dup differs: bfd lines", len(nb), "fd lines", len(nr))
        if eb.strip(): print("   bfd err:", eb[:200])
        if er.strip(): print("   fd err :", er[:200])
    else:
        print(f"ok   {name:20s} rc={rb} n={len(nb)}")
print(f"\ntotal={len(cases)} diffs={mis}")
