import os, subprocess, json

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BGREP = os.path.join(TOOLS, "bin-bgrep", "bgrep.exe")
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\differ"
os.makedirs(BASE, exist_ok=True)

def run(cmd, inp=None, timeout=120):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, input=inp, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

# corpus: text dir with several files
d = os.path.join(BASE, "corpus")
os.makedirs(d, exist_ok=True)
open(os.path.join(d, "a.txt"), "w", newline="\n").write(
    "alpha beta gamma\n"
    "Alpha BETA\n"
    "foo bar\n"
    "foobar baz\n"
    "line with 123 and 456\n"
    "tab\tsep\there\n"
    "trailing spaces   \n"
    "caf\u00e9 na\u00efve \u03bb\n"
    "multi\n"
    "line match\n"
    "end\n")
open(os.path.join(d, "b.md"), "w", newline="\n").write("# title\n\nfoo\nbar foo\n")
open(os.path.join(d, "c.log"), "w", newline="\n").write("ERROR one\ninfo two\nERROR three\n")

cases = [
    ("basic", [], ["foo"]),
    ("ignore_case", ["-i"], ["alpha"]),
    ("word", ["-w"], ["foo"]),
    ("line", ["-x"], ["foo bar"]),
    ("invert", ["-v"], ["foo"]),
    ("only", ["-o"], ["[0-9]+"]),
    ("only_i", ["-io"], ["[a-z]+"]),
    ("max_count", ["-m", "1"], ["ERROR"]),
    ("count_matches", ["--count-matches"], ["o"]),
    ("multiline_U", ["-U"], ["foo\\nbar"]),
    ("multiline_dotall", ["-U", "--multiline-dotall"], ["foo.bar"]),
    ("multiple_e", ["-e", "alpha", "-e", "gamma"], []),
    ("files_with", ["-l"], ["foo"]),
    ("json", ["--json"], ["ERROR"]),
    ("replace", ["-r", "<$0>"], ["foo"]),
    ("glob_md", ["-g", "*.md"], ["foo"]),
    ("hidden_no", [], ["title"]),
    ("crlf_anchor", ["-x"], ["one needle"]),
]
src = os.path.join(d, ".")
print("=== bgrep vs rg differential (stdout normalized: CRLF->LF) ===")
for name, flags, pats in cases:
    cmd_pats = []
    for p in pats:
        cmd_pats.append(p)
    # both: place flags then patterns then path
    b = [BGREP] + flags + cmd_pats + [d]
    r = [RG] + flags + cmd_pats + [d]
    rb, ob, eb = run(b, timeout=30)
    rr, orr, er = run(r, timeout=30)
    obn = ob.replace(b"\r\n", b"\n"); orn = orr.replace(b"\r\n", b"\n")
    # normalize paths prefix differences
    same = obn == orn
    if not same:
        sb = set(obn.splitlines()); sr = set(orn.splitlines())
        onlyb = list(sb - sr)[:3]; onlyr = list(sr - sb)[:3]
    else:
        onlyb = onlyr = []
    print(f"{name:18s} rc={rb}/{rr} same={same} bytes={len(ob)}/{len(orr)}")
    if not same:
        print("   only bgrep:", [x[:90] for x in onlyb])
        print("   only rg   :", [x[:90] for x in onlyr])
    if eb.strip(): print("   bgrep stderr:", eb[:160])
    if er.strip(): print("   rg    stderr:", er[:160])
