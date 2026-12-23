import os, shutil
base = os.path.expanduser("~/blood-build/src/apps/bjq")

def rd(rel):
    p = os.path.join(base, rel)
    if not os.path.exists(p + ".orig"):
        shutil.copy(p, p + ".orig")
    return p, open(p, encoding="utf-8").read()

def wr(p, s):
    open(p, "w", encoding="utf-8").write(s)

def rep(s, old, new, cnt=1):
    assert s.count(old) == cnt, "expected %d got %d: %r" % (cnt, s.count(old), old[:90])
    return s.replace(old, new, cnt)

# 1. lint: literal str owns its value
p, s = rd("stdlib/collections_dates.blood")
s = rep(s, 'Value.Str { value: "%Y-%m-%dT%H:%M:%SZ".clone() }', 'Value.Str { value: "%Y-%m-%dT%H:%M:%SZ" }')
wr(p, s)

# 2. stdlib_tests: jq 1.8.2 todate expectations
p, s = rd("stdlib_tests.blood")
old = r"""    assert run_filter("-62135596800 | todate", "null", true)? == "\"0001-01-01T00:00:00Z\""
    assert run_filter("253402300799 | todate", "null", true)? == "\"9999-12-31T23:59:59Z\""
    assert refuses("todate", "-62135596801")
    assert refuses("todate", "253402300800")
"""
new = r"""    // jq's todate is strftime("%Y-%m-%dT%H:%M:%SZ"): %Y is not zero-padded below 1000 and
    // glibc formats years outside 0000..9999 instead of refusing them.
    assert run_filter("-62135596800 | todate", "null", true)? == "\"1-01-01T00:00:00Z\""
    assert run_filter("253402300799 | todate", "null", true)? == "\"9999-12-31T23:59:59Z\""
    assert run_filter("-62135596801 | todate", "null", true)? == "\"0-12-31T23:59:59Z\""
    assert run_filter("253402300800 | todate", "null", true)? == "\"10000-01-01T00:00:00Z\""
    assert refuses("todate", "\"x\"")
"""
s = rep(s, old, new)
wr(p, s)

# 3. cli_tests: jq applies -c/--tab/--indent in command-line order
p, s = rd("cli_tests.blood")
old = r"""        // ... and -c is still the one-line layout.
        let (cc, oc, _) = cli_text(json, ["-c", "--indent", "0", "."])?
        assert cc == 0u8 && oc == "{\"a\":[1],\"b\":2}\n"
"""
new = r"""        // jq applies -c, --tab and --indent in command-line order: a later layout flag undoes
        // -c, and a later -c makes the output compact again.
        let (cc, oc, _) = cli_text(json, ["-c", "--indent", "0", "."])?
        assert cc == 0u8 && oc == o0
        let (cm, om, _) = cli_text(json, ["--indent", "0", "-c", "."])?
        assert cm == 0u8 && om == "{\"a\":[1],\"b\":2}\n"
        let (ct, ot, _) = cli_text("[1]", ["-c", "--tab", "."])?
        assert ct == 0u8 && ot == "[\n\t1\n]\n"
        let (tc, o2, _) = cli_text("[1]", ["--tab", "-c", "."])?
        assert tc == 0u8 && o2 == "[1]\n"
"""
s = rep(s, old, new)
wr(p, s)

# 4. language_tests: new regression test
p, s = rd("language_tests.blood")
anchor = '    check_faults(URID_BAD) { k => k is .Runtime }\n}\n'
block = '\n/// `todate` is jq\'s `strftime("%Y-%m-%dT%H:%M:%SZ")` (seconds or broken-down array), and\n/// `{@fmt "...": v}` is a format string in object-key position, as jq\'s grammar allows.\npriv const JQ427_CASES: [(str, str, str); 13] = [\n    ("todate", "1700000000", "\\"2023-11-14T22:13:20Z\\""),\n    ("gmtime | todate", "1700000000", "\\"2023-11-14T22:13:20Z\\""),\n    ("todate", "253402300800", "\\"10000-01-01T00:00:00Z\\""),\n    ("todate", "[]", "\\"1899-12-31T00:00:00Z\\""),\n    ("todate", "[2024,2,15]", "\\"2024-03-15T00:00:00Z\\""),\n    ("todate", "[2024,13,1]", "\\"2025-02-01T00:00:00Z\\""),\n    ("todate", "-62135596800", "\\"1-01-01T00:00:00Z\\""),\n    ("{@base64 \\"k\\":3}", "null", "{\\"k\\":3}"),\n    ("{@uri \\"a b\\":3}", "null", "{\\"a b\\":3}"),\n    ("{@base64 \\"a\\\\(1)b\\":3}", "null", "{\\"aMQ==b\\":3}"),\n    ("{@nope \\"x\\":1}", "null", "{\\"x\\":1}"),\n    ("{@base64 \\"k\\"}", "{\\"k\\":5}", "{\\"k\\":5}"),\n    ("{@base64 \\"a\\\\(1)b\\"}", "null", "{\\"aMQ==b\\":null}"),\n]\npriv const JQ427_BAD: [(str, str); 4] = [\n    ("todate", "\\"x\\""),\n    ("todate", "null"),\n    ("todate", "true"),\n    ("todate", "1e18"),\n]\ntest "todate matches jq strftime on arrays and years past 9999, and format strings work as object keys" {\n    check_eval(JQ427_CASES)?\n    check_faults(JQ427_BAD) { k => k is .Runtime }\n}\n'
assert s.count(anchor) == 1
if "JQ427_CASES" not in s:
    s = s.replace(anchor, anchor + block, 1)
    wr(p, s)
print("jq #427 tests applied")
