#!/usr/bin/env python3
"""Random TOML fuzz: btoml --toml 1.0 --tagged vs Python 3.12 tomllib (valid docs + single-byte mutations)."""
import datetime as dt, json, math, random, subprocess, sys, pathlib, tempfile, tomllib

BTOML = "/home/a3090/blood-build/tools/btoml"
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 2
N = int(sys.argv[2]) if len(sys.argv) > 2 else 400
random.seed(seed)
W = pathlib.Path(tempfile.mkdtemp(prefix="tomlfuzz-"))

KEYS = ["a", "b", "c", "key_1", "k-2", "name", "x", "z9", "z", "tbl", "arr", "nested"]
SIMPLE_STR = ['"hello"', '"a\\tb"', '"q\\"uote"', "'lit\\eral'", '""', "''", '"unicode \\u00e9"', '"line"',
              "'c:\\path'", '"esc \\\\ \\n"', '"emoji \\U0001F600"']
NUM = ["0", "1", "-1", "+42", "1_000", "0x1F", "0o17", "0b1010", "3.14", "-0.5", "1e3", "1e-2", "+1.5e+2",
       "inf", "+inf", "-inf", "nan", "0.0", "-0.0", "6.626e-34", "0xdead_beef"]
DATE = ["1979-05-27T07:32:00Z", "1979-05-27T00:32:00-07:00", "1979-05-27T15:32:00.999999Z",
        "1979-05-27T07:32:00", "1979-05-27T00:32:00.999999", "1979-05-27", "07:32:00", "00:32:00.999999",
        "1979-05-27 07:32:00Z"]
BOOL = ["true", "false"]


def rval(depth=0):
    r = random.random()
    if r < 0.22: return random.choice(NUM)
    if r < 0.42: return random.choice(SIMPLE_STR)
    if r < 0.52: return random.choice(DATE)
    if r < 0.58: return random.choice(BOOL)
    if depth < 2 and r < 0.80:
        return "[" + ", ".join(rval(depth + 1) for _ in range(random.randint(0, 3))) + "]"
    if depth < 2 and r < 0.95:
        items = ", ".join(f"{random.choice(KEYS)} = {rval(depth + 1)}" for _ in range(random.randint(0, 3)))
        return "{ " + items + " }"
    return random.choice(NUM)


def rkey():
    r = random.random()
    if r < 0.7: return random.choice(KEYS)
    if r < 0.8: return '"quoted key"'
    if r < 0.9: return "'lit key'"
    return f"{random.choice(KEYS)}.{random.choice(KEYS)}"


def rdoc():
    out = []
    used_tbl = set()
    for _ in range(random.randint(1, 10)):
        r = random.random()
        if r < 0.55:
            out.append(f"{rkey()} = {rval()}")
        elif r < 0.75:
            t = random.choice(KEYS)
            out.append(f"[{t}]")
            for _ in range(random.randint(0, 4)):
                out.append(f"{random.choice(KEYS)} = {rval()}")
        else:
            t = random.choice(KEYS)
            out.append(f"[[{t}]]")
            for _ in range(random.randint(0, 3)):
                out.append(f"{random.choice(KEYS)} = {rval()}")
    return "\n".join(out) + "\n"


def btoml_tagged(data):
    r = subprocess.run([BTOML, "--toml", "1.0", "--tagged"], input=data.encode(), capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def norm_tagged(v):
    if isinstance(v, list):
        return [norm_tagged(x) for x in v]
    if isinstance(v, dict) and "type" in v and "value" in v:
        t, val = v["type"], v["value"]
        if t == "integer":
            return ("int", int(val))
        if t == "float":
            return ("float", float(val))
        if t == "bool":
            return ("bool", val == "true")
        if t in ("datetime", "datetime-local", "date-local", "time-local"):
            return ("dt", t, val.replace(" ", "T").replace("z", "Z"), None)
        return ("str", val) if t == "string" else (t, val)
    return {k: norm_tagged(x) for k, x in v.items()}


def to_tagged(v):
    """Convert a tomllib value tree to toml-test tagged shape using Python-side formatting."""
    if isinstance(v, dict):
        return {k: to_tagged(x) for k, x in v.items()}
    if isinstance(v, list):
        return [to_tagged(x) for x in v]
    if isinstance(v, bool):
        return {"type": "bool", "value": "true" if v else "false"}
    if isinstance(v, int):
        return {"type": "integer", "value": str(v)}
    if isinstance(v, float):
        return {"type": "float", "value": repr(v)}
    if isinstance(v, str):
        return {"type": "string", "value": v}
    if isinstance(v, dt.datetime):
        s = v.isoformat()
        if s.endswith("+00:00"):
            s = s[:-6] + "Z"
        return {"type": "datetime", "value": s}
    if isinstance(v, dt.date):
        return {"type": "date-local", "value": v.isoformat()}
    if isinstance(v, dt.time):
        return {"type": "time-local", "value": v.isoformat()}
    raise TypeError(type(v))


def norm_py(v):
    if isinstance(v, dict):
        return {k: norm_py(x) for k, x in v.items()}
    if isinstance(v, list):
        return [norm_py(x) for x in v]
    if isinstance(v, bool):
        return ("bool", v)
    if isinstance(v, int):
        return ("int", v)
    if isinstance(v, float):
        return ("float", v)
    if isinstance(v, str):
        return ("str", v)
    if isinstance(v, dt.datetime):
        s = v.isoformat()
        return ("dt", "datetime", s.replace(" ", "T").replace("z", "Z"), None)
    if isinstance(v, dt.date):
        return ("dt", "date-local", v.isoformat(), None)
    if isinstance(v, dt.time):
        return ("dt", "time-local", v.isoformat(), None)
    return ("other", repr(v))


def cmp_leaves(a, b, path=""):
    """a = btoml tagged-normalized, b = python-normalized; return first difference or None."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return f"{path}: keys differ {sorted(set(a) ^ set(b))}"
        for k in a:
            d = cmp_leaves(a[k], b[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return f"{path}: len {len(a)} vs {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            d = cmp_leaves(x, y, f"{path}[{i}]")
            if d:
                return d
        return None
    if isinstance(a, tuple) and isinstance(b, tuple):
        if a[0] != b[0]:
            return f"{path}: type {a[0]} vs {b[0]}"
        if a[0] == "float":
            if math.isnan(a[1]) and math.isnan(b[1]):
                return None
            if a[1] == b[1]:
                return None
            return f"{path}: float {a[1]} vs {b[1]}"
        if a[0] == "dt":
            # compare parsed datetimes
            def parse(t, val):
                try:
                    if t == "datetime":
                        return dt.datetime.fromisoformat(val.replace("Z", "+00:00"))
                    if t == "datetime-local":
                        return dt.datetime.fromisoformat(val)
                    if t == "date-local":
                        return dt.date.fromisoformat(val)
                    return dt.time.fromisoformat(val)
                except Exception:
                    return val
            if parse(a[1], a[2]) == parse(b[1], b[2]):
                return None
            return f"{path}: dt {a[1:3]} vs {b[1:3]}"
        if a[1] != b[1]:
            return f"{path}: value {a[1]!r} vs {b[1]!r}"
        return None
    return f"{path}: shape {a!r} vs {b!r}"


valid_diffs = []
reject_mismatch = []
n_ok = 0
n_valid = 0
for i in range(N):
    doc = rdoc()
    try:
        py = tomllib.loads(doc)
        py_ok = True
    except Exception as e:
        py_ok = False
        py_err = str(e)
    rc, out, err = btoml_tagged(doc)
    bt_ok = rc == 0
    if py_ok and bt_ok:
        n_valid += 1
        try:
            bt = json.loads(out)
        except Exception as e:
            valid_diffs.append(("json", doc, str(e), out[:200]))
            continue
        d = cmp_leaves(norm_tagged(bt), norm_py(py))
        if d:
            valid_diffs.append((d, doc, None, None))
        else:
            n_ok += 1
    elif py_ok != bt_ok:
        reject_mismatch.append((py_ok, rc, err.strip()[:120], doc))

print(f"seed={seed} docs={N} both-valid={n_valid} equal={n_ok} valid_diffs={len(valid_diffs)} accept-reject-mismatch={len(reject_mismatch)}")
for d in valid_diffs[:8]:
    print("=" * 60)
    print("VALID DIFF:", d[0])
    print(d[1][:500])
for m in reject_mismatch[:8]:
    print("=" * 60)
    print(f"MISMATCH tomllib_ok={m[0]} btoml_rc={m[1]} err={m[2]!r}")
    print(m[3][:500])

# --- mutations: accept/reject parity vs tomllib
mm = []
for i in range(N):
    doc = rdoc().encode()
    if not doc:
        continue
    b = bytearray(doc)
    for _ in range(random.randint(1, 2)):
        pos = random.randrange(len(b))
        op = random.random()
        if op < 0.45:
            b[pos] = random.choice(b' \t\n{}[]=,."\'\\#0123456789abcxyz-+_:')
        elif op < 0.75:
            del b[pos]
        else:
            b.insert(pos, random.choice(b' \n{}[]=,."\'\\#abc019-+'))
    data = bytes(b)
    try:
        tomllib.loads(data.decode("utf-8"))
        py_ok = True
    except Exception:
        py_ok = False
    rc, out, err = btoml_tagged(data.decode("utf-8", "replace"))
    bt_ok = rc == 0
    if py_ok != bt_ok:
        mm.append((py_ok, rc, err.strip()[:140], data))
print(f"mutations={N} accept-reject-mismatch={len(mm)}")
for m in mm[:12]:
    print("=" * 60)
    print(f"MUT MISM tomllib_ok={m[0]} btoml_rc={m[1]} err={m[2]!r}")
    print(repr(m[3][:400]))
