import json, os, random, subprocess, sys

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")
rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 20261223)
N = int(sys.argv[2]) if len(sys.argv) > 2 else 1200

DOCS = [
    {"a": [1, 2, {"b": "x"}], "s": "caf\u00e9", "n": 3, "o": {"k": True, "z": None}, "f": 1.5},
    [1, 2, 3, 4, 5],
    {"users": [{"id": 1, "name": "ann", "tags": ["a", "b"]}, {"id": 2, "name": "bob", "tags": []}], "total": 3},
]

STRS = ['"a"', '"b"', '"x"', '"caf\u00e9"', '"1"', '""', '"k"', '"users"', '"tags"', '","', '" "']
NUMS = ["0", "1", "2", "3", "-1", "0.5", "10"]
LITS = STRS + NUMS + ["true", "false", "null", "[]", "{}"]

FIELDS = [".a", ".s", ".n", ".o", ".f", ".k", ".z", ".id", ".name", ".tags", ".users", ".total", ".[0]", ".[1]", ".[2]", ".[-1]", ".[]"]
FUNCS0 = ["length", "keys", "type", "tojson", "add", "min", "max", "sort", "reverse", "unique", "flatten", "tostring", "tonumber",
          "ascii_upcase", "ascii_downcase", "arrays", "objects", "numbers", "nulls", "booleans", "strings", "iterables", "scalars",
          "values", "not", "empty", "floor", "round", "abs", "to_entries", "from_entries", "implode?"]

def lit(): return rng.choice(LITS)
def field(): return rng.choice(FIELDS)

def term(d):
    """Simple expression producing a value (may emit multiple for generators)."""
    r = rng.random()
    if d <= 0 or r < 0.25:
        return rng.choice([".", field(), lit()])
    if r < 0.36:
        return f"({term(d-1)}) | {term(d-1)}"
    if r < 0.44:
        return f"({term(d-1)}), ({term(d-1)})"
    if r < 0.53:
        return f"[{term(d-1)}]"
    if r < 0.60:
        return "{" + rng.choice(["a", "b", "k", "id", "name"]) + ": " + term(d-1) + "}"
    if r < 0.68:
        return f"map({term(d-1)})"
    if r < 0.74:
        return f"select({cond(d-1)})"
    if r < 0.80:
        f = rng.choice(["length", "keys", "type", "tojson", "add", "sort", "reverse", "unique", "flatten", "tostring", "numbers", "strings", "values", "not", "values"])
        return f"({term(d-1)}) | {f}"
    if r < 0.86:
        op = rng.choice(["+", "-", "*", "/", "%", "//"])
        return f"({term(d-1)}) {op} ({term(d-1)})"
    if r < 0.90:
        op = rng.choice(["==", "!=", "<", "<=", ">", ">="])
        return f"({term(d-1)}) {op} ({term(d-1)})"
    if r < 0.94:
        op = rng.choice(["and", "or"])
        return f"({cond(d-1)}) {op} ({cond(d-1)})"
    if r < 0.97:
        return f"if {cond(d-1)} then {term(d-1)} else {term(d-1)} end"
    return f"{rng.choice(['.a', '.b', '.[0]', '.k'])}"

def cond(d):
    r = rng.random()
    if d <= 0 or r < 0.35:
        return rng.choice(["true", "false", "null", f"{field()} == {lit()}", f"{field()} != {lit()}", f"{field()} > {lit()}", "length > 0", "has(\"a\")", "has(\"users\")", "type == \"array\"", "type == \"object\""])
    if r < 0.55:
        return f"({cond(d-1)}) and ({cond(d-1)})"
    if r < 0.7:
        return f"({cond(d-1)}) or ({cond(d-1)})"
    if r < 0.85:
        return f"not ({cond(d-1)})"
    return f"({term(d-1)}) == ({term(d-1)})"

def program():
    d = rng.randint(1, 3)
    r = rng.random()
    if r < 0.12:
        return f"[limit({rng.randint(0,3)}; {term(d)})]"
    if r < 0.22:
        return f"first({term(d)})"
    if r < 0.32:
        return f"try ({term(d)}) catch \"ERR\""
    if r < 0.40:
        return f"reduce (.[]? , 1) as $x ({rng.choice(['0','[]','{}','null','\"\"'])}; . {rng.choice(['+','*','=='])} $x)"
    if r < 0.46:
        return f"{term(d)} as $v | [{term(d)}]"
    if r < 0.52:
        return f"[.[]? | select({cond(d)})] | length"
    if r < 0.58:
        return f"path({field()})"
    if r < 0.64:
        return f"paths"
    if r < 0.70:
        return f"{field()} |= ({term(d)})"
    if r < 0.76:
        return f"del({field()})"
    if r < 0.82:
        return f"getpath({field()})"
    if r < 0.86:
        return f"setpath({field()}; {term(d)})"
    if r < 0.90:
        return f"[splits({rng.choice(['\"a\"','\"[\", \",\"', '\",\"'])})]"
    if r < 0.94:
        return f"walk({term(d)})"
    return f"to_entries"
    # combined below not reached

def run(exe, prog, doc):
    try:
        p = subprocess.run([exe, "-c", prog], input=json.dumps(doc).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

out_diff = []
rc_diff = []
tested = 0
for i in range(N):
    prog = program()
    doc = rng.choice(DOCS)
    rb, ob, eb = run(BJQ, prog, doc)
    rr, orr, er = run(JQ, prog, doc)
    tested += 1
    if rb == rr and ob == orr:
        continue
    rec = {"prog": prog, "doc": doc, "b_rc": rb, "r_rc": rr, "b": ob[:200].decode("utf-8", "replace"), "r": orr[:200].decode("utf-8", "replace"), "b_err": eb[:200].decode("utf-8", "replace"), "r_err": er[:200].decode("utf-8", "replace")}
    if rb != rr:
        rc_diff.append(rec)
    else:
        out_diff.append(rec)

print("tested", tested, "output diffs", len(out_diff), "rc diffs", len(rc_diff))
for label, lst in (("OUT", out_diff), ("RC", rc_diff)):
    for rec in lst[:12]:
        print(f"--- {label} prog: {rec['prog']}")
        print(f"    doc: {json.dumps(rec['doc'], ensure_ascii=False)[:80]}")
        print(f"    bjq rc={rec['b_rc']} out={rec['b'][:140]!r} err={rec['b_err'][:120]!r}")
        print(f"    jq  rc={rec['r_rc']} out={rec['r'][:140]!r} err={rec['r_err'][:120]!r}")
json.dump({"out": out_diff, "rc": rc_diff}, open(os.path.join(BASE, "prog_fuzz_diffs.json"), "w"), ensure_ascii=False, indent=1)
