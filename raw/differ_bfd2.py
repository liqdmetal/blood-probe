import os, shutil, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BFD = os.path.join(TOOLS, "bin-bfd", "bfd.exe")
FD = os.path.join(TOOLS, "bin-fd", "fd-v10.5.2-x86_64-pc-windows-msvc", "fd.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\bfd-differ"

def run(exe, args, cwd=BASE):
    p = subprocess.run([exe] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")

def show(name, args):
    rb, ob, eb = run(BFD, args); rr, orr, er = run(FD, args)
    print(f"## {name} args={args}")
    print("  bfd:", sorted(x.replace(b'\\', b'/') for x in ob.split(b'\n') if x)[:6], "rc", rb, eb[:100])
    print("  fd :", sorted(x.replace(b'\\', b'/') for x in orr.split(b'\n') if x)[:6], "rc", rr, er[:100])

show("p_fwd", ["-p", "sub/deep", "."])
show("p_back", ["-p", "sub\\\\deep", "."])
show("p_re_dot", ["-p", "sub.deep", "."])
show("p_no_p", ["sub/deep", "."])
show("exec_placeholders", ["-x", "echo", "{/}|{//}|{|{.|}|{/.}", "", "sub/deep/f.txt"])
show("exec_batch", ["-X", "echo", "", "sub/deep"])

print("\n=== --tracked vs git ls-files ===")
T = r"C:\Users\Administrator\.cache\tmp\blood-bench\bfd-git"
if os.path.exists(T):
    shutil.rmtree(T)
os.makedirs(T)
subprocess.run(["git", "init", "-q"], cwd=T)
for rel in ["a.txt", "sub/b.txt", "sub/c.md", ".hidden.txt", "deleted.txt"]:
    p = os.path.join(T, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write("x\n")
open(os.path.join(T, ".gitignore"), "w").write("*.md\n")
subprocess.run(["git", "add", "-A", "-f"], cwd=T)
subprocess.run(["git", "-c", "user.email=a@b.c", "-c", "user.name=t", "commit", "-q", "-m", "x"], cwd=T, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
os.remove(os.path.join(T, "deleted.txt"))
p = subprocess.run(["git", "ls-files"], cwd=T, stdout=subprocess.PIPE)
print("git ls-files:", sorted(p.stdout.decode().split()))
rb, ob, eb = run(BFD, ["--tracked", "", "."], cwd=T)
print("bfd --tracked:", sorted(x.decode() for x in ob.splitlines()), "rc", rb, eb[:200])
rb, ob, eb = run(BFD, ["--tracked", "-H", "", "."], cwd=T)
print("bfd --tracked -H:", sorted(x.decode() for x in ob.splitlines()), "rc", rb, eb[:200])
rb, ob, eb = run(BFD, ["--tracked", "", "."], cwd=r"C:\V52Lab")
print("bfd --tracked outside repo: rc", rb, ob[:100], eb[:200])
