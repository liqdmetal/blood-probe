import os, subprocess

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")

exprs = [
    ("any", '[[1,2],[3,4]] | any(.[]; . > 3)'),
    ("all", '[[1,2],[3,4]] | all(.[]; . < 5)'),
    ("flatten", '[[1,[2,[3]]]] | flatten'),
    ("flatten1", '[[1,[2,[3]]]] | flatten(1)'),
    ("with_entries", '{"a":1,"b":2} | with_entries(.value += 1)'),
    ("walk", '{"a":[1,2]} | walk(if type == "number" then .+1 else . end)'),
    ("del", '{"a":1,"b":2} | del(.a)'),
    ("ltrimstr", '"foobar" | ltrimstr("foo")'),
    ("rtrimstr", '"foobar" | rtrimstr("bar")'),
    ("startswith", '"foobar" | startswith("foo")'),
    ("indices", '"abcabc" | indices("bc")'),
    ("index", '"abcabc" | index("bc")'),
    ("rindex", '"abcabc" | rindex("bc")'),
    ("min_by", '[{"a":3},{"a":1}] | min_by(.a)'),
    ("nth", '[10,20,30] | nth(1)'),
    ("until", '1 | until(. > 4; . + 1)'),
    ("while", '1 | [while(. < 4; . + 1)]'),
    ("recurse", '{"a":{"b":1}} | [recurse(.[]?)] | length'),
    ("splits", '"a,b,c" | [splits(",")]'),
    ("group_by", '[{"k":1},{"k":2},{"k":1}] | group_by(.k) | length'),
    ("sort_by", '[{"k":2},{"k":1}] | sort_by(.k) | map(.k)'),
    ("unique_by", '[{"k":1},{"k":1}] | unique_by(.k) | length'),
    ("limit", '[limit(2; 1,2,3)]'),
    ("range", '[range(3)]'),
    ("sqrt", '9 | sqrt'),
    ("test", '"cafe" | test("^ca")'),
    ("scan", '"a1b2" | [scan("[0-9]")]'),
    ("sub", '"abc" | sub("b"; "X")'),
    ("gsub", '"abcb" | gsub("b"; "X")'),
    ("capture", '"abc" | capture("(?<x>b)")'),
    ("match", '"abc" | match("b").offset'),
    ("split", '"a,b" | split(",")'),
    ("join", '["a","b"] | join("-")'),
    ("ascii_downcase", '"ABC" | ascii_downcase'),
    ("ascii_upcase", '"abc" | ascii_upcase'),
    ("min", '[3,1,2] | min'),
    ("max", '[3,1,2] | max'),
    ("first_last", '[first(1,2), last(1,2)]'),
    ("indices_str", '"hello" | indices("l")'),
    ("paths", '{"a":{"b":1}} | [paths]'),
    ("getpath", '{"a":{"b":1}} | getpath(["a","b"])'),
    ("setpath", '{} | setpath(["a"]; 1)'),
    ("delpaths", '{"a":1,"b":2} | delpaths([["a"]])'),
    ("leaf_paths", '{"a":{"b":1}} | [leaf_paths] | length'),
    ("env", 'env | type'),
    ("inputs", '[inputs]'),
    ("tostream", '{"a":1} | [tostream] | length'),
    ("fromstream", '[1,"a",2] | fromstream(.[]) '),
    ("to_entries_alt", '{"a":1} | to_entries'),
    ("bsearch", '[1,2,3] | bsearch(2)'),
    ("pick", '{"a":1,"b":2} | pick(.a)'),
    ("getpath_alt", '{"a":1} | . | tojson | fromjson'),
    ("abs", '-3 | fabs'),
    ("drem", '5.5 | floor, ceil, round'),
    ("indices_empty", '"abc" | indices("")'),
    ("inputs_err", 'try input catch "no input"'),
    ("splits_regex", '"a1b2c" | [splits("[0-9]")]'),
    ("ltrimstr_non", '1 | ltrimstr("x")'),
    ("obj_merge", '{"a":1} * {"b":2}'),
    ("obj_mul_deep", '{"a":{"x":1}} * {"a":{"y":2}}'),
    ("arr_sub", '[1,2,3] - [2]'),
    ("str_repeat", '"ab" * 3'),
]

def run(exe, expr):
    try:
        p = subprocess.run([exe, "-nc", expr], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

mis = []
for name, expr in exprs:
    rb, ob, eb = run(BJQ, expr)
    rr, orr, er = run(JQ, expr)
    same = rb == rr and ob == orr
    tag = "ok"
    if not same:
        tag = "MISMATCH"
        mis.append(name)
    if tag != "ok":
        print(f"{tag} {name:16s} rc={rb}/{rr} bjq_out={ob[:70]!r} jq_out={orr[:70]!r} bjq_err={eb[:90]!r} jq_err={er[:60]!r}")
    else:
        print(f"ok       {name:16s} rc={rb} out={ob[:50]!r}")
print(f"\ntotal={len(exprs)} mismatches={len(mis)}: {mis}")
