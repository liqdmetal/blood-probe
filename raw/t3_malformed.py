import os, subprocess
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\adv"
BGREP = r"C:\Users\Administrator\.cache\tmp\blood-tools\bin-bgrep\bgrep.exe"
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
files = {
    "invalid_utf8.txt": b"ok needle line\n\xff\xfe bad bytes \x80\x81 needle\nERROR needle\n",
    "nul.txt": b"before\x00after needle\nneedle after nul\n",
    "longline.txt": b"a" * (10 * 1024 * 1024) + b" needle\n",
    "nonewline.txt": b"no trailing newline needle",
    "crlf.txt": b"one needle\r\ntwo needle\r\n",
}
def run(cmd):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        return p.returncode, p.stdout[:300], p.stderr[:200]
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""
for fn, data in files.items():
    p = os.path.join(BASE, fn); open(p, "wb").write(data)
    for flags in (["-c"], ["-a", "-c"], ["-n"]):
        rb, ob, eb = run([BGREP] + flags + ["needle", p])
        rr, orr, er = run([RG] + flags + ["needle", p])
        print(f"{fn:18s} flags={' '.join(flags):6s} b={rb}:{ob[:60]!r}{eb[:60]!r}")
        print(f"{'':18s} {'':14s} r={rr}:{orr[:60]!r}{er[:60]!r}")
