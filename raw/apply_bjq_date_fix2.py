import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")
mt = os.path.join(base, "jq_stdlib/math_time.blood")
bt = os.path.join(base, "builtins_tests.blood")

for f in (mt, bt):
    if not os.path.exists(f + ".orig"):
        shutil.copy(f, f + ".orig")
    shutil.copy(f + ".orig", f)

# ---- math_time.blood ----
s = open(mt, encoding="utf-8").read()

old_fn = '''/// jq requires eight numeric fields. Formatting trusts even inconsistent
/// weekday/year-day values; only conversion to epoch seconds normalizes them.
/// Guard all float-to-integer conversions and all name table lookups.
priv fn civil_of_array(v: Value) -> Option<CivilTime> fails { Fault } {
    let .List { items } = v else { return .None }
    if items.len() < 8 { return .None }
    let nums: [i64; 8] = [0i64; 8]
    for i in 0..8u64 {
        let .Number(n) = items.get(i) else { return .None }
        let .Some(field) = field_in_i32(text_f64(n.text)) else {
            fail runtime("error converting number of seconds since epoch to datetime")
        }
        nums[i] = field
    }
    if !year_in_range(nums[0]) {
        fail runtime("error converting number of seconds since epoch to datetime")
    }
    .Some(CivilTime {
        y: nums[0], mo: nums[1], d: nums[2], hh: nums[3],
        mm: nums[4], ss: nums[5], wday: nums[6], yday: nums[7],
    })
}'''

new_fn = '''/// jq zips tm with the array, filling absent fields with zero (year 0 is
/// 1900), then calls timegm() to normalize the struct in place: out-of-range
/// months, days and times roll over and wday/yday are recomputed. Guard
/// float-to-integer conversions, the year range and the name table lookups.
priv fn civil_of_array(v: Value) -> Option<CivilTime> fails { Fault } {
    let .List { items } = v else { return .None }
    let nums: [i64; 8] = [1900i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64, 0i64]
    let count: u64 = if items.len() > 8u64 { 8u64 } else { items.len() }
    for i in 0..count {
        let .Number(n) = items.get(i) else { return .None }
        let .Some(field) = field_in_i32(text_f64(n.text)) else {
            fail runtime("error converting number of seconds since epoch to datetime")
        }
        nums[i] = field
    }
    if !year_in_range(nums[0]) {
        fail runtime("error converting number of seconds since epoch to datetime")
    }
    let raw = CivilTime {
        y: nums[0], mo: nums[1], d: nums[2], hh: nums[3],
        mm: nums[4], ss: nums[5], wday: nums[6], yday: nums[7],
    }
    checked_civil(civil_epoch(raw))
}'''

assert old_fn in s, "civil_of_array block mismatch"
s = s.replace(old_fn, new_fn, 1)

old2 = '''    let text = format_civil(c, fmt[..end])
    if text.len() == 0 { fail runtime("${name}/1: unknown system failure") }
'''
new2 = '''    let text = format_civil(c, fmt[..end])
    if text.len() == 0 && end > 0u64 { fail runtime("${name}/1: unknown system failure") }
'''
assert old2 in s, "empty-format block mismatch"
s = s.replace(old2, new2, 1)
open(mt, "w", encoding="utf-8").write(s)

# ---- builtins_tests.blood ----
t = open(bt, encoding="utf-8").read()
reps = [
    ('test "jq 1.7.1 trusts all eight strftime fields and bounds-checks the tables" {',
     'test "jq 1.8.2 fills absent strftime fields with zero and normalizes like timegm" {'),
    ('    assert r2_msg("[1970,0,1,0,0,0] | strftime(\\"%A %j\\")", "null") == "strftime/1 requires parsed datetime inputs"',
     '    assert r2_run("[1970,0,1,0,0,0] | strftime(\\"%A %j\\")", "null")? == "\\"Thursday 001\\""'),
    ('    assert r2_run("[2020,13,1,0,0,0,0,0] | strftime(\\"%F %a %b %j\\")", "null")? == "\\"2020-14-01 Sun ? 001\\""',
     '    assert r2_run("[2020,13,1,0,0,0,0,0] | strftime(\\"%F %a %b %j\\")", "null")? == "\\"2021-02-01 Mon Feb 032\\""'),
    ('    assert r2_run("[2020,0,1,0,0,0,9,999] | strftime(\\"%a %j\\")", "null")? == "\\"? 1000\\""',
     '    assert r2_run("[2020,0,1,0,0,0,9,999] | strftime(\\"%a %j\\")", "null")? == "\\"Wed 001\\""'),
    ('    assert r2_run("[2020,0,1,25,61,61,0,0] | strftime(\\"%F %T\\")", "null")? == "\\"2020-01-01 25:61:61\\""',
     '    assert r2_run("[2020,0,1,25,61,61,0,0] | strftime(\\"%F %T\\")", "null")? == "\\"2020-01-02 02:02:01\\""'),
    ('    assert r2_msg("0 | strftime(\\"\\")", "null") == "strftime/1: unknown system failure"',
     '    assert r2_run("0 | strftime(\\"\\")", "null")? == "\\"\\""'),
    ('    assert r2_run(r#"[500,0,-1,0,0,0,0,-2] | strftime(\"%C|%02C|%e|%j\")"#, "null")? == r#""5|05|-1|-01""#',
     '    assert r2_run(r#"[500,0,-1,0,0,0,0,-2] | strftime(\"%C|%02C|%e|%j\")"#, "null")? == r#""4|04|30|364""#'),
    ('    assert r2_msg("[2020,13,1,0,0,0] | mktime", "null") == "mktime requires parsed datetime inputs"',
     '    assert r2_run("[2020,13,1,0,0,0] | mktime", "null")? == "1612137600"'),
]
for a, b in reps:
    assert a in t, "test line not found: " + a[:80]
    t = t.replace(a, b, 1)
open(bt, "w", encoding="utf-8").write(t)
print("patched v2")
