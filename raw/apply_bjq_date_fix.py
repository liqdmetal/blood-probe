import os, shutil, sys

base = os.path.expanduser("~/blood-build/src/apps/bjq")
mt = os.path.join(base, "jq_stdlib/math_time.blood")
bt = os.path.join(base, "builtins_tests.blood")

for path in (mt, bt):
    orig = path + ".orig"
    if not os.path.exists(orig):
        shutil.copy(path, orig)

# ---- math_time.blood ----
s = open(mt, encoding="utf-8").read()

old_doc = """/// jq requires eight numeric fields. Formatting trusts even inconsistent
/// weekday/year-day values; only conversion to epoch seconds normalizes them.
"""
new_doc = """/// jq fills missing numeric fields with zero (its tm defaults; year 0 means
/// 1900). Formatting trusts even inconsistent weekday/year-day values; only
/// conversion to epoch seconds normalizes them.
"""
if old_doc in s:
    s = s.replace(old_doc, new_doc, 1)

old1 = """    let .List { items } = v else { return .None }
    if items.len() < 8 { return .None }
    let nums: [i64; 8] = [0i64; 8]
    for i in 0..8u64 {
        let .Number(n) = items.get(i) else { return .None }
"""
new1 = """    let .List { items } = v else { return .None }
    let nums: [i64; 8] = [1900i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64]
    let count: u64 = if items.len() > 8u64 { 8u64 } else { items.len() }
    for i in 0..count {
        let .Number(n) = items.get(i) else { return .None }
"""
assert old1 in s, "civil_of_array block not found"
s = s.replace(old1, new1, 1)

old2 = """    let text = format_civil(c, fmt[..end])
    if text.len() == 0 { fail runtime("${name}/1: unknown system failure") }
"""
new2 = """    let text = format_civil(c, fmt[..end])
    if text.len() == 0 && end > 0u64 { fail runtime("${name}/1: unknown system failure") }
"""
if old2 in s:
    s = s.replace(old2, new2, 1)
else:
    print("WARN: empty-format block not found (maybe different type suffix needed)")

open(mt, "w", encoding="utf-8").write(s)

# ---- builtins_tests.blood ----
t = open(bt, encoding="utf-8").read()
t = t.replace('test "jq 1.7.1 trusts all eight strftime fields and bounds-checks the tables" {',
              'test "jq 1.8.2 fills missing strftime fields with zero and bounds-checks the tables" {')
t = t.replace('    assert r2_msg("[1970,0,1,0,0,0] | strftime(\\"%A %j\\")", "null") == "strftime/1 requires parsed datetime inputs"',
              '    assert r2_run("[1970,0,1,0,0,0] | strftime(\\"%A %j\\")", "null")? == "\\"Thursday 001\\""')
t = t.replace('    assert r2_msg("[2020,13,1,0,0,0] | mktime", "null") == "mktime requires parsed datetime inputs"',
              '    assert r2_run("[2020,13,1,0,0,0] | mktime", "null")? == "1612137600"')
open(bt, "w", encoding="utf-8").write(t)
print("patched")
