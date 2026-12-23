import json, os, subprocess, sys, time, hashlib

BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench"
TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
OUT = os.path.join(BASE, "out")
os.makedirs(OUT, exist_ok=True)

BGREP = os.path.join(TOOLS, "bin-bgrep", "bgrep.exe")
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
BOU = os.path.join(TOOLS, "bin-bdu", "bdu.exe")
BAWK = os.path.join(TOOLS, "bin-bawk", "bawk.exe")
JQ = os.path.join(TOOLS, "jq.exe")
RG = r"C:\Users\Administrator\AppData\Local\hermes\tools\ripgrep-15.2.0-win32-x64\rg.exe"
LOG = os.path.join(BASE, "log50.txt")
ND = os.path.join(BASE, "ndjson15.ndjson")
SRC = os.path.join(BASE, "src")

def run(cmd, outfile, runs=5, warm=1):
    ts = []
    for i in range(runs + warm):
        with open(outfile, "wb") as fo:
            t0 = time.perf_counter()
            p = subprocess.run(cmd, stdout=fo, stderr=subprocess.PIPE)
            dt = time.perf_counter() - t0
        if i >= warm:
            ts.append(dt)
    ts.sort()
    return {"median": ts[len(ts)//2], "min": ts[0], "runs": [round(t, 4) for t in ts], "rc": p.returncode, "err": p.stderr[:200].decode("utf-8", "replace")}

def h(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:16]

results = {}
def bench(name, blood_cmd, base_cmd, out_suffix=""):
    ob = os.path.join(OUT, name + ".blood.out")
    orr = os.path.join(OUT, name + ".base.out")
    b = run(blood_cmd, ob)
    r = run(base_cmd, orr)
    same = (h(ob) == h(orr))
    bsize = os.path.getsize(ob); rsize = os.path.getsize(orr)
    results[name] = {"blood_ms": round(b["median"]*1000, 1), "base_ms": round(r["median"]*1000, 1),
                     "speedup": round(r["median"]/b["median"], 2) if b["median"] > 0 else None,
                     "identical": same, "bytes": [bsize, rsize],
                     "blood_rc": b["rc"], "base_rc": r["rc"], "blood_err": b["err"], "base_err": r["err"],
                     "blood_runs": b["runs"], "base_runs": r["runs"]}
    print(f"{name:22s} blood={results[name]['blood_ms']:8.1f}ms  base={results[name]['base_ms']:8.1f}ms  x{results[name]['speedup']}  identical={same} bytes={bsize}/{rsize} rc={b['rc']}/{r['rc']}")
    if b["err"]: print("   blood stderr:", b["err"][:160])
    if r["err"]: print("   base  stderr:", r["err"][:160])

# A. 50 MB log regex
bench("log_regex_n", [BGREP, "-n", "ERROR .*timeout", LOG], [RG, "-n", "ERROR .*timeout", LOG])
bench("log_count", [BGREP, "-c", "ERROR .*timeout", LOG], [RG, "-c", "ERROR .*timeout", LOG])
bench("log_i", [BGREP, "-ic", "error .*timeout", LOG], [RG, "-ic", "error .*timeout", LOG])

# B. folder searches
bench("src_count_fn", [BGREP, "-c", "-F", "fn ", SRC], [RG, "-c", "-F", "fn ", SRC])
bench("src_files_kw", [BGREP, "-l", "namespace", SRC], [RG, "-l", "namespace", SRC])

# C. JSON filter
bench("nd_filter", [BJQ, "-c", "select(.score > 95) | .id", ND], [JQ, "-c", "select(.score > 95) | .id", ND])
bench("nd_names", [BJQ, "-r", "select(.active == true) | .name", ND], [JQ, "-r", "select(.active == true) | .name", ND])

# D. awk count
bench("awk_err", [BAWK, '$3=="ERROR"{n++} END{print n}', LOG], ["C:/Program Files/Git/usr/bin/gawk.exe", '$3=="ERROR"{n++} END{print n}', LOG])

print(json.dumps(results, indent=1))
json.dump(results, open(os.path.join(BASE, "bench_results.json"), "w"), indent=1)
