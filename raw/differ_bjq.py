import os, subprocess, json

TOOLS = r"C:\Users\Administrator\.cache\tmp\blood-tools"
BJQ = os.path.join(TOOLS, "bin-bjq", "bjq.exe")
JQ = os.path.join(TOOLS, "jq.exe")
BASE = r"C:\Users\Administrator\.cache\tmp\blood-bench\differ"
os.makedirs(BASE, exist_ok=True)

def run(cmd, inp, timeout=20):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, input=inp, timeout=timeout)
        return p.returncode, p.stdout.replace(b"\r\n", b"\n"), p.stderr
    except subprocess.TimeoutExpired:
        return "TIMEOUT", b"", b""

DOC = b'{"a":1,"b":2,"s":"caf\\u00e9","nan":0.1,"big":9007199254740993,"arr":[3,1,2],"obj":{"x":1,"y":[true,null,"hi"]},"emoji":"\\ud83d\\ude00"}\n'
ND = b'{"k":"a","n":1}\n{"k":"b","n":2}\n{"k":"a","n":3}\n'
FLT = b'{"a":0.1,"b":0.2}\n'

cases = [
    ("identity", ["-c", "."], DOC),
    ("arith_float", ["-c", ".a + .b"], FLT),
    ("big_int", ["-c", ".big"], DOC),
    ("big_int_plus", ["-c", ".big + 1"], DOC),
    ("keys", ["-c", "keys"], DOC),
    ("keys_sorted", ["-Sc", "."], DOC),
    ("length_str", ["-c", ".s | length"], DOC),
    ("utf8_out", ["-r", ".s"], DOC),
    ("emoji", ["-r", ".emoji"], DOC),
    ("to_entries", ["-c", "to_entries"], DOC),
    ("from_entries", ["-c", "to_entries | from_entries"], DOC),
    ("sort_by", ["-c", ".arr | sort"], DOC),
    ("sort_by_path", ["-c", "sort_by(.n)"], ND),
    ("group_by", ["-c", "group_by(.k) | map({k: .[0].k, c: length})"], ND),
    ("unique", ["-c", "map(.k) | unique"], ND),
    ("base64", ["-r", ".s | @base64"], DOC),
    ("uri", ["-r", " \"a b/c?d\" | @uri"], DOC),
    ("csv", ["-r", "[[\"a\",\"b,c\",1]] | @csv"], DOC),
    ("tsv", ["-r", "[[\"a\",\"b\\tc\",1]] | @tsv"], DOC),
    ("sh", ["-r", "[\"it's\"] | @sh"], DOC),
    ("test", ["-c", "test(\"^caf\")"], DOC),
    ("sub", ["-r", "sub(\"caf\"; \"X\")"], DOC),
    ("gsub", ["-r", "gsub(\"\\\\d\"; \"#\")"], ND),
    ("scan", ["-c", "[scan(\"[a-z]\")] | length"], DOC),
    ("split_join", ["-r", "split(\",\") | join(\"|\")"], DOC),
    ("has", ["-c", "has(\"a\"), has(\"zz\")"], DOC),
    ("paths", ["-c", "[paths] | length"], DOC),
    ("arg", ["-c", "--arg", "x", "hello", "$x"], DOC),
    ("argjson", ["-c", "--argjson", "x", "{\"z\":1}", "$x.z"], DOC),
    ("slurp", ["-sc", "length"], ND),
    ("raw_input", ["-Rsc", "split(\"\\n\") | length"], ND),
    ("null_input", ["-nc", "[1,2,3] | add"], DOC),
    ("limit", ["-c", "[limit(2; .k)]"], ND),
    ("alternative", ["-c", "(.zz // \"d\")"], DOC),
    ("try_catch", ["-c", "(.a | .[0])? // \"e\""], DOC),
    ("tojson", ["-rc", "tojson"], DOC),
    ("fromjson", ["-c", "\"{\\\"x\\\":1}\" | fromjson"], DOC),
    ("add", ["-c", "add"], ND),
    ("any_all", ["-c", "[any(.n > 2), all(.n > 0)]"], ND),
    ("explode_implode", ["-c", "\"caf\\u00e9\" | explode | implode"], DOC),
    ("ascii_upcase", ["-r", "\"caf\\u00e9 ok\" | ascii_upcase"], DOC),
    ("to_number", ["-c", "\"12.5\" | tonumber"], DOC),
    ("flatten", ["-c", "[1,[2,[3]]] | flatten"], DOC),
    ("transpose", ["-c", "[[1,2],[3,4,5]] | transpose"], DOC),
    ("reduce", ["-nc", "reduce range(5) as $i (0; . + $i)"], DOC),
    ("foreach", ["-c", "[foreach .[] as $x (0; . + $x; .)]"], b"[1,2,3]\n"),
    ("format_text", ["-r", "@text"], DOC),
    ("env_check", ["-c", "env | type"], DOC),
    ("sort_keys_obj", ["-c", ".obj"], DOC),
    ("optional_chain", ["-c", ".obj.y[2]// \"none\""], DOC),
    ("minus_elem", ["-c", ".arr - [1]"], DOC),
    ("contains", ["-c", "(.s | contains(\"caf\"))"], DOC),
    ("utf8_keys_pass", ["-c", "with_entries(.value |= . ) | keys"], DOC),
]

mismatches = []
for name, flags, inp in cases:
    rb, ob, eb = run([BJQ] + flags + [], inp) if False else (None, None, None)
    # split flags list into exe args (+ possibly filter) - our cases carry flags and filter in same list; last elem is filter unless flags end with value args
    # We composed args as: flags..., filter. For cases with --arg etc., the list already includes everything in order; jq/bjq take FILTER after options, so pass as-is.
    args = flags
    rb, ob, eb = run([BJQ] + args, inp)
    rr, orr, er = run([JQ] + args, inp)
    same = (rb == rr) and (ob == orr)
    if not same:
        mismatches.append((name, rb, rr, ob, orr, eb, er))
        print(f"MISMATCH {name:16s} rc={rb}/{rr}")
        print("   bjq:", ob[:200], "err:", eb[:160])
        print("   jq :", orr[:200], "err:", er[:160])
    else:
        print(f"ok       {name:16s} rc={rb} bytes={len(ob)}")
print(f"\ntotal={len(cases)} mismatches={len(mismatches)}")
