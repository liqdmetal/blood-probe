import os, shutil, json, subprocess

base = os.path.expanduser("~/blood-build/src/apps/bjq")

def rd(rel):
    p = os.path.join(base, rel)
    if not os.path.exists(p + ".orig"):
        shutil.copy(p, p + ".orig")
    return p, open(p, encoding="utf-8").read()

def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)

def bs(x):
    return '"' + x.replace('\\', '\\\\').replace('"', '\\"') + '"'

# 1. stream/reader.blood: jq's message for a bare token that starts with a single quote
p, s = rd("stream/reader.blood")
old = '            let msg = if literal { "Invalid literal" } else { "Invalid numeric literal" }\n'
new = (
    "            // jq's check_literal gives this error whenever the scanned bare token opens with `'`.\n"
    "            let msg = if text.len > 0 && text.byte(0) == 39u8 {\n"
    "                \"Invalid string literal; expected \\\", but got '\"\n"
    "            } else if literal {\n"
    "                \"Invalid literal\"\n"
    "            } else {\n"
    "                \"Invalid numeric literal\"\n"
    "            }\n"
)
if old in s:
    wr(p, s.replace(old, new, 1))

# 2. cli_tests.blood: regression test; expected strings come from jq 1.8.2's own output
cases = ["{'a': 123}", "['x']", "'x'", "{\"a\": 'b'}"]
jq = os.path.expanduser("~/blood-build/jq")
lines = ["\n// fromjson: jq's check_literal reports a bare token opening with a single quote as a string-literal error.\n",
         'test "fromjson reports jq 1.8.2 single-quote literal message" {\n',
         "    provide { std.sys.MemFs } {\n"]
for n, c in enumerate(cases):
    inp = json.dumps(c)
    res = subprocess.run([jq, "-c", "try fromjson catch ."], input=inp, capture_output=True, text=True, check=True)
    want = res.stdout
    lines.append('        let (rc%d, out%d, err%d) = cli_text(%s, ["-c", "try fromjson catch ."])?\n' % (n, n, n, bs(inp)))
    lines.append('        assert out%d == %s && err%d == ""\n' % (n, bs(want), n))
lines.append("    }\n}\n")
p, s = rd("cli_tests.blood")
if "single-quote literal message" not in s:
    wr(p, s + "".join(lines))
print("fromjson fix applied")
