import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")
lp = os.path.join(base, "language_tests.blood")
if not os.path.exists(lp + ".orig"):
    shutil.copy(lp, lp + ".orig")
s = open(lp + ".orig", encoding="utf-8").read()

anchor = '''test "walk, limit, skip, nth, isempty, until, while and repeat match jq" {
    check_eval(GEN)?
    assert run_stream("[nth((0.5,1.5);10,20,error(\\"unused\\"))]", "null", .None)? == "[10,20]"
    check_cli(CLI_LIMIT)?
}
'''
assert s.count(anchor) == 1, "anchor not found"

pre = '''/// walk(f) takes only the first output of each object child (jq's `reduce`) and streams every
/// output of `f`; array elements are still collected completely (`map`).
priv const WALK_LAZY: [(str, str); 5] = [
    ("{\\"a\\":1} | walk(if type == \\"number\\" then (5, error(\\"boom\\")) else . end)", "{\\"a\\":5}"),
    ("{\\"a\\":{\\"b\\":1}} | walk(if type == \\"number\\" then (5, error(\\"boom\\")) else . end)", "{\\"a\\":{\\"b\\":5}}"),
    ("{\\"a\\":[1,2]} | walk(if type == \\"array\\" then (sort, error(\\"boom\\")) else . end)", "{\\"a\\":[1,2]}"),
    ("[{\\"a\\":1}] | walk(if type == \\"number\\" then (., error(\\"boom\\")) else . end)", "[{\\"a\\":1}]"),
    ("{\\"a\\":1} | walk(if type == \\"number\\" then (5, 6) else . end)", "{\\"a\\":5}"),
]
priv const WALK_COLLECT: [(str, str); 2] = [
    ("[1] | walk(if type == \\"number\\" then (5, error(\\"boom\\")) else . end)", "null"),
    ("[[1]] | walk(if type == \\"array\\" then (., error(\\"boom\\")) else . end)", "null"),
]
priv const WALK_CLI: [CliCase; 2] = [
    CliCase { stdin: "", flags: .Null, filter: "1 | walk(1, error(\\"boom\\"))", rc: 5, out: "1\\n", err: .Contains("boom") },
    CliCase { stdin: "", flags: .Null, filter: "\\"x\\" | walk(\\"a\\", \\"b\\", error(\\"boom\\"))", rc: 5, out: "\\"a\\"\\n\\"b\\"\\n", err: .Contains("boom") },
]
test "walk consumes one object-child output and streams f outputs before a fault, like jq" {
    check_null(WALK_LAZY)?
    check_faults(WALK_COLLECT) { k => k is .Runtime }
    check_cli(WALK_CLI)?
}

'''
s = s.replace(anchor, pre + anchor, 1)
open(lp, "w", encoding="utf-8").write(s)
print("walk tests added")
