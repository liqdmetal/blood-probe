import json, os, random, subprocess, sys

BASE = os.path.expanduser("~/blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

DOCS = [
    {"a": [1, 2, {"b": "x"}], "s": "caf\u00e9", "n": 3, "o": {"k": True, "z": None}, "f": 1.5},
    [1, 2, 3, 4, 5],
    {"users": [{"id": 1, "name": "ann", "tags": ["a", "b"]}, {"id": 2, "name": "bob", "tags": []}], "total": 3},
    {"x": {"y": {"z": [1, [2, [3, {"w": "deep"}]]]}}, "arr": [{"k": "b", "v": 2}, {"k": "a", "v": 1}, {"k": "b", "v": 3}]},
    "STRASSE café \u00df \u03c3 \u6f22\u5b57 123",
]

STR_EXPRS = ['"a"', '"b"', '"caf\u00e9"', '"k"', '""', '"x y"', '"\\u00e9"', '"ff"', '"ab"']
NUM_EXPRS = ["0", "1", "2", "-1", "0.5", "1.5", "10", "1000000"]

def field():
    return random.choice([".a", ".s", ".n", ".o", ".f", ".k", ".z", ".id", ".name", ".tags", ".users", ".total",
                          ".x.y.z", ".arr", ".w", ".[0]", ".[1]", ".[2]", ".[-1]", ".[3]"])

def lit():
    return random.choice(STR_EXPRS + NUM_EXPRS + ["true", "false", "null", "[]", "{}"])

def term(d):
    r = random.random()
    if d <= 0 or r < 0.20:
        return random.choice([".", field(), lit()])
    choices = [
        lambda: f"({term(d-1)}) | {term(d-1)}",
        lambda: f"({term(d-1)}), ({term(d-1)})",
        lambda: f"[{term(d-1)}]",
        lambda: f"map({term(d-1)})",
        lambda: f"({term(d-1)}) {random.choice(['+','-','*','/','%','//'])} ({term(d-1)})",
        lambda: f"({term(d-1)}) | length",
        lambda: f"({term(d-1)}) | tojson",
        lambda: f"({term(d-1)}) | fromjson",
        lambda: f"sort_by({term(d-1)})",
        lambda: f"group_by({term(d-1)}) | map(length)",
        lambda: f"unique_by({term(d-1)})",
        lambda: f"min_by({term(d-1)}), max_by({term(d-1)})",
        lambda: f"[range({random.randint(0,4)}) | {term(d-1)}]",
        lambda: f"[limit({random.randint(0,3)}; {field()})]",
        lambda: f"({term(d-1)}) | {random.choice(['flatten','flatten(1)','transpose','combinations','to_entries','from_entries','tostream','fromstream', 'bsearch(2)', 'implode?', 'explode', 'ascii_downcase', 'ascii_upcase', 'ltrimstr(\"a\")', 'rtrimstr(\"a\")', 'startswith(\"a\")', 'endswith(\"a\")', 'splits(\"a\")', 'split(\",\")', 'join(\",\")', 'test(\"a\")', 'match(\"a\")', 'capture(\"(?<x>a)\")', 'sub(\"a\"; \"Z\")', 'gsub(\"a\"; \"Z\")', 'scan(\"a\")', '@base64', '@base64d', '@uri', '@csv', '@tsv', '@html', '@sh', '@json', '@text', 'indices(\"a\")', 'index(\"a\")', 'rindex(\"a\")'])}",
        lambda: f"({term(d-1)}) |= ({term(d-1)})",
        lambda: f"del({field()})",
        lambda: f"delpaths([[{random.choice(['\"a\"','0','1','\"x\"'])}]])",
        lambda: f"getpath({field()})",
        lambda: f"setpath({field()}; {term(d-1)})",
        lambda: f"paths",
        lambda: f"path({field()})",
        lambda: f"[paths] | length",
        lambda: f"pick({field()})",
        lambda: f"walk({term(d-1)})",
        lambda: f"[recurse(.[]?; {cond(d-1)})] | length",
        lambda: f"({field()}) as $v | [{term(d-1)} | tostring] | join(\",\")",
        lambda: f"\"x\\(({term(d-1)})|tojson)y\"",
        lambda: f"reduce ({field()} // empty) as $x ({random.choice(['0','[]','{}','null'])}; . {random.choice(['+','=='])} $x)",
        lambda: f"[foreach ({field()} // empty) as $x (0; . + 1; [$x, .])] | length",
        lambda: f"label $out | [{field()} | if {cond(d-1)} then break $out else . end]",
        lambda: f"def f(g): g | g; f({term(d-1)})",
        lambda: f"try ({term(d-1)}) catch (\"ERR\" | length)",
        lambda: f"first({field()} // empty)",
        lambda: f"isempty({field()})",
        lambda: f"isempty(empty)",
        lambda: f"({term(d-1)}) | numbers",
        lambda: f"({term(d-1)}) | values | values",
    ]
    return random.choice(choices)()

def cond(d):
    r = random.random()
    if d <= 0 or r < 0.35:
        return random.choice(["true", "false", "null", f"{field()} == {lit()}", f"{field()} != {lit()}",
                              f"({field()}) > 0", "length > 0", "has(\"a\")", "has(\"users\")", "has(0)", "has(\"x\")",
                              "type == \"array\"", "type == \"object\"", "type == \"string\"", "type == \"number\"",
                              f"({term(d-1)}) | length > 1"])
    if r < 0.5:
        return f"({cond(d-1)}) and ({cond(d-1)})"
    if r < 0.65:
        return f"({cond(d-1)}) or ({cond(d-1)})"
    if r < 0.8:
        return f"not ({cond(d-1)})"
    return f"({cond(d-1)}) | not"

def program():
    r = random.random()
    if r < 0.10:
        return f"if {cond(2)} then {term(2)} elif {cond(1)} then {term(1)} else {term(2)} end"
    if r < 0.18:
        return f"def g($x): $x + ({term(1)}); g({term(1)})"
    if r < 0.24:
        return f"{term(2)} as $p | {term(2)} | $p"
    if r < 0.30:
        return f"[{term(2)} | select({cond(1)})]"
    if r < 0.36:
        return f"try ({term(2)}) catch \"ERR\""
    if r < 0.42:
        return f"({term(2)}) // \"default\""
    if r < 0.48:
        return f"limit(3; {term(2)})"
    return term(3)

def run(exe, prog, doc):
    try:
        p = subprocess.run([exe, "-c", prog], input=json.dumps(doc).encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=4)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

seed = int(sys.argv[1]); n = int(sys.argv[2])
random.seed(seed)
out_diff, rc_diff = [], []
for i in range(n):
    prog = program()
    doc = random.choice(DOCS)
    rb, ob, eb = run(BJQ, prog, doc)
    rr, orr, er = run(JQ, prog, doc)
    if rb == rr and ob == orr:
        continue
    rec = {"prog": prog, "doc": doc, "b_rc": rb, "r_rc": rr, "b": ob[:240].decode("utf-8", "replace"), "r": orr[:240].decode("utf-8", "replace"),
           "b_err": eb[:240].decode("utf-8", "replace"), "r_err": er[:240].decode("utf-8", "replace")}
    (rc_diff if rb != rr else out_diff).append(rec)

print(f"seed {seed}: tested {n} output diffs {len(out_diff)} rc diffs {len(rc_diff)}")
for label, lst in (("OUT", out_diff), ("RC", rc_diff)):
    for rec in lst[:15]:
        print(f"--- {label} prog: {rec['prog']}")
        print(f"    doc: {json.dumps(rec['doc'], ensure_ascii=False)[:90]}")
        print(f"    bjq rc={rec['b_rc']} out={rec['b'][:150]!r} err={rec['b_err'][:130]!r}")
        print(f"    jq  rc={rec['r_rc']} out={rec['r'][:150]!r} err={rec['r_err'][:130]!r}")
json.dump({"out": out_diff, "rc": rc_diff}, open(os.path.join(BASE, f"prog_fuzz2_{seed}.json"), "w"), ensure_ascii=False, indent=1)
