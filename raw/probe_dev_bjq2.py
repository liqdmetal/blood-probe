import os, subprocess

HOME = os.path.expanduser("~")
BASE = os.path.join(HOME, "blood-build")
BJQ = os.path.join(BASE, "bjq-dev")
JQ = os.path.join(BASE, "jq")

def run(exe, args, data=b""):
    p = subprocess.run([exe] + args, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
    return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr.replace(b"\r\n", b"\n")

cases = [
    ("folding_strasse", ["-nc", '"Stra\\u00dfe" | test("strasse"; "i")'], b""),
    ("folding_ss", ["-nc", '"\\u00df" | test("ss"; "i")'], b""),
    ("folding_ligature", ["-nc", '"\\ufb01" | test("fi"; "i")'], b""),
    ("folding_jcaron", ["-nc", '"\\u01f0" | test("j\\u030c"; "i")'], b""),
    ("folding_sigma", ["-nc", '"\\u03c2" | test("\\u03c3"; "i")'], b""),
    ("lookahead", ["-nc", '"foobar" | test("foo(?=bar)")'], b""),
    ("lookbehind", ["-nc", '"foobar" | test("(?<=foo)bar")'], b""),
    ("backref", ["-nc", '"aa" | test("(a)\\\\1")'], b""),
    ("atomic", ["-nc", '"aa" | test("(?>a)a")'], b""),
    ("class_b", ["-nc", '"\\b" | test("[\\\\b]")'], b""),
    ("split_re_flags", ["-nc", '"a1b2c" | split("\\\\d"; "")'], b""),
    ("named_perl", ["-nc", '"abc" | capture("(?P<x>b)")'], b""),
    ("negzero", ["-n", "-0"], b""),
    ("negzero_f", ["-n", "-0.0"], b""),
    ("ltrim_nonstring", ["-nc", '1 | ltrimstr("x")'], b""),
    ("nan", ["."], b'{"x": NaN}\n'),
    ("infinity", ["."], b'{"x": Infinity}\n'),
    ("nesting_300", ["."], b"[" * 300 + b"]" * 300 + b"\n"),
    ("stream", ["--stream", "."], b'{"a":[1,2]}\n'),
    ("ascii_a", ["-a", "."], '"caf\u00e9"\n'.encode()),
    ("seq", ["--seq", "."], b'\x1e{"a":1}\n'),
    ("depth1000", ["."], b"[" * 1000 + b"]" * 1000 + b"\n"),
]
for name, args, data in cases:
    rb, ob, eb = run(BJQ, args, data)
    rr, orr, er = run(JQ, args, data)
    same = (rb == rr and ob == orr)
    tag = "SAME" if same else "DIFF"
    print(f"{tag} {name:18s} bjq rc={rb} out={ob[:70]!r} err={eb[:90]!r}")
    if not same:
        print(f"     jq  rc={rr} out={orr[:70]!r} err={er[:90]!r}")
