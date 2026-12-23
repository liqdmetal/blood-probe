import os, random, shutil, sys, time
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench"
os.makedirs(BASE, exist_ok=True)
random.seed(7)

# --- 50 MB log ---
logp = os.path.join(BASE, "log50.txt")
if not os.path.exists(logp):
    levels = ["INFO", "INFO", "INFO", "DEBUG", "WARN", "ERROR"]
    paths = ["/api/v1/orders", "/api/v1/users", "/api/v1/items", "/health", "/api/v2/search", "/auth/login", "/metrics"]
    msgs = ["request completed", "cache miss for key session", "upstream slow", "retrying after failure", "connection reset by peer",
            "timeout while waiting for upstream", "user session refreshed", "database query took too long", "ok"]
    sizes = ["12ms", "4ms", "88ms", "1.2s", "30ms", "301ms"]
    t0 = 1766500000.0
    n = 0
    with open(logp, "w", encoding="utf-8", newline="\n") as f:
        buf = []
        i = 0
        while n < 50 * 1024 * 1024:
            lvl = random.choice(levels)
            ip = "10.%d.%d.%d" % (random.randint(0,255), random.randint(0,255), random.randint(1,254))
            tm = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t0 + i))
            ms = random.randint(0, 999)
            msg = random.choice(msgs)
            if lvl == "ERROR" and random.random() < 0.6:
                msg = "timeout while waiting for upstream"
            line = "%s.%03dZ %-5s %s GET %s %d %s %s i=%d\n" % (tm, ms, lvl, ip, random.choice(paths), random.choice([200,200,200,404,500]), random.choice(sizes), msg, i)
            buf.append(line); n += len(line.encode()); i += 1
            if len(buf) >= 5000:
                f.write("".join(buf)); buf = []
        f.write("".join(buf))
    print("log50", os.path.getsize(logp))

# --- 15 MB NDJSON ---
ndp = os.path.join(BASE, "ndjson15.ndjson")
if not os.path.exists(ndp):
    names = ["alpha","bravo","charlie","delta","echo","foxtrot","golf","hotel","india","juliet"]
    sizes_j = 0
    with open(ndp, "w", encoding="utf-8", newline="\n") as f:
        i = 0
        buf = []
        while sizes_j < 15 * 1024 * 1024:
            rec = '{"id":%d,"name":"%s-%d","tags":["%s","%s"],"score":%.2f,"active":%s,"note":"item %d from lot %d"}\n' % (
                i, random.choice(names), i, random.choice(names), random.choice(names), random.uniform(0, 100), "true" if random.random() < 0.7 else "false", i, random.randint(1, 500))
            buf.append(rec); sizes_j += len(rec.encode()); i += 1
            if len(buf) >= 5000:
                f.write("".join(buf)); buf = []
        f.write("".join(buf))
    print("ndjson15", os.path.getsize(ndp), "records", i)

# --- src tree copy (skills dir) ---
srcp = os.path.join(BASE, "src")
if not os.path.isdir(srcp):
    shutil.copytree(r"C:\Users\Administrator\AppData\Local\hermes\skills", srcp)
    print("src copied")
print("done")
