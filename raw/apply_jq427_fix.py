import os, shutil

base = os.path.expanduser("~/blood-build/src/apps/bjq")

def load(rel):
    p = os.path.join(base, rel)
    if not os.path.exists(p + ".orig"):
        shutil.copy(p, p + ".orig")
    return p, open(p, encoding="utf-8").read()

def save(p, s):
    open(p, "w", encoding="utf-8").write(s)

def rep(s, old, new, cnt=1):
    assert s.count(old) == cnt, "expected %d got %d: %r" % (cnt, s.count(old), old[:100])
    return s.replace(old, new, cnt)

# ---- stdlib/collections_dates.blood: todate = strftime("%Y-%m-%dT%H:%M:%SZ") like jq's builtin.jq
p, s = load("stdlib/collections_dates.blood")
start = s.index("priv fn todate_into(input: Value, mut out: buf<Value>) fails { Fault } {\n    match input {")
end = s.index("\n}\n", s.index('        other => fail runtime("${value_noun(other)} is not a number of seconds"),', start)) + 3
new_todate = '''/// `todate` is jq's `todateiso8601`, i.e. `strftime("%Y-%m-%dT%H:%M:%SZ")`: it accepts seconds or
/// a broken-down array and reports jq's strftime errors ("strftime/1 requires parsed datetime
/// inputs") for anything else. Years past 9999 print with five digits as glibc's strftime does.
priv fn todate_into(input: Value, mut out: buf<Value>) needs { QueryHost } fails { Fault } {
    out.push(time_apply(Builtin.Strftime, input, Value.Str { value: "%Y-%m-%dT%H:%M:%SZ".clone() })?)
}
'''
s = s[:start] + new_todate + s[end:]
save(p, s)

# ---- main.blood: -c / --tab / --indent take effect in command-line order (jq's last flag wins)
p, s = load("main.blood")
s = rep(s, "    let layout: Layout = Layout.Spaces { width: INDENT }\n",
           "    let layout: Layout = Layout.Spaces { width: INDENT }\n    let compact_flag: bool = false\n")
s = rep(s, '''        } else if f == "tab" {
            layout = Layout.Tabs
        } else if f == "indent" {
            if show is .Run { layout = parse_indent(h.text ?? "")? }
''',
           '''        } else if f == "compact_output" {
            compact_flag = true
        } else if f == "tab" {
            layout = Layout.Tabs
            compact_flag = false
        } else if f == "indent" {
            if show is .Run {
                layout = parse_indent(h.text ?? "")?
                compact_flag = false
            }
''')
s = rep(s, "        compact: r.compact_output,\n", "        compact: compact_flag,\n")
save(p, s)

# ---- query/primary.blood: `{@fmt "...": v}` format strings as object keys (jq allows this)
p, s = load("query/primary.blood")
s = rep(s, '''            let value = parse_stages(mut p, .Member)?
            entries.push(Entry { key: Key.Expr { node }, value })
        } else if c == 36u8 {
''',
           '''            let value = parse_stages(mut p, .Member)?
            entries.push(Entry { key: Key.Expr { node }, value })
        } else if c == 64u8 {
            let node: NodeId = parse_format(mut p)?
            p.skip()
            if p.eat(58u8) {
                let value: NodeId = parse_stages(mut p, .Member)?
                entries.push(Entry { key: Key.Expr { node }, value })
            } else {
                let id: NodeId = p.add(Node.Identity)
                let field: NodeId = p.add(Node.DynIndex { target: id, key: node, optional: false })
                entries.push(Entry { key: Key.Expr { node }, value: field })
            }
        } else if c == 36u8 {
''')
save(p, s)

print("jq #427 patch applied")
