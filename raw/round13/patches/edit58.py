s=open('p2758.py',encoding='utf-8').read()
def r(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
r('json_submatches(mut out, chunk, start, subs, first, next,','json_submatches(mut out, chunk, chunk, start, subs, first, next,')
r('json_submatches(mut out, body, 0, subs,','json_submatches(mut out, text, body, 0, subs,')
r('mut out: std.bytes.Bytes, body: [u8], base: u64, subs','mut out: std.bytes.Bytes, text: [u8], body: [u8], base: u64, subs')
r('json_data(mut out, body[sm.start..sm.end])','json_data(mut out, text[sm.start..sm.end])')
r('/// Appends `subs[first..last]` (offsets into `body`) relative to the record starting at `base`, and\n/// closes the record [[json_record_open]] opened. `caps` holds the captures of every match of `body`.',
'/// Appends `subs[first..last]` (offsets into `text`) relative to the record starting at `base`, and\n/// closes the record [[json_record_open]] opened. Replacements expand over `body`, a prefix of `text`\n/// whose matches `caps` holds.')
i=s.index("sub('/apps/bgrep/output_tests.blood'")
s=s[:i]+r'''sub('/apps/bgrep/output_tests.blood',[("""test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
""",r"""/// Every `match` record of a `--json` run over `f.txt`, without the part they all share.
priv fn json_match_records(args: [str], input: str) -> Vec<str> fails { Fault, regex.Refused, std.os.Errno, NotFound } {
    let shared: str = r#"{"type":"match","data":{"path":{"text":"f.txt"},"lines":{"text":"#
    let (_, out) = cli_run_slice(args, input, "f.txt", true)?
    let recs: Vec<str> = Vec.new()
    for line in out.split("\n") {
        if std.text.starts_with(line, shared) { recs.push(line[shared.len..line.len].clone()) }
    }
    recs
}

test "-U --json gives each line its own record unless one match crosses the boundary" {
    let e0: str = r#"{"match":{"text":""},"start":0,"end":0}"#
    let e1: str = r#"{"match":{"text":""},"start":1,"end":1}"#
    let e2: str = r#"{"match":{"text":""},"start":2,"end":2}"#
    let nl2: str = r#"{"match":{"text":"\n"},"start":2,"end":3}"#
    let line_1: str = r#""ab\n"},"line_number":1,"absolute_offset":0,"submatches":["#
    let line_2: str = r#""cd\n"},"line_number":2,"absolute_offset":3,"submatches":["#
    for pat in [r"\W*", r"\s*"] {
        let recs: Vec<str> = json_match_records(["-U", "--json", pat.clone()], "ab\ncd\n")?
        assert recs == ["$line_1$e0,$e1,$nl2]}}", "$line_2$e1,$nl2]}}"]
    }
    let words: Vec<str> = json_match_records(["-U", "--json", r"\w+\n|x*"], "ab\ncd\n")?
    let ab: str = r#"{"match":{"text":"ab\n"},"start":0,"end":3}"#
    let cd: str = r#"{"match":{"text":"cd\n"},"start":0,"end":3}"#
    assert words == ["$line_1$ab]}}", "$line_2$cd]}}"]
    let tail: Vec<str> = json_match_records(["-U", "--json", r"b\n|"], "ab\ncd\n")?
    let b_nl: str = r#"{"match":{"text":"b\n"},"start":1,"end":3}"#
    assert tail == ["$line_1$e0,$b_nl]}}", "$line_2$e1,$e2]}}"]

    // Lines 1-2 share a record because `b\nc` crosses; line 3 does not join them.
    let joined: Vec<str> = json_match_records(["-U", "--json", r"b\nc|d\n|"], "ab\ncd\nef\n")?
    let pair: str = r#""ab\ncd\n"},"line_number":1,"absolute_offset":0,"submatches":["#
    let cross: str = r#"{"match":{"text":"b\nc"},"start":1,"end":4},{"match":{"text":"d\n"},"start":4,"end":6}"#
    let line_3: str = r#""ef\n"},"line_number":3,"absolute_offset":6,"submatches":["#
    assert joined == ["$pair$e0,$cross]}}", "$line_3$e1,$e2]}}"]

    // Captures and look-behind still see the whole block, not just the record's own line.
    for (engine, pat) in [("--engine=default", r"(b)\n|(c)|"), ("-P", r"(b)\n|(?<=\n)(c)|")] {
        let reps: Vec<str> = json_match_records([engine.clone(), "-U", "--json", "-r", "<$$1$$2>", pat.clone()], "ab\ncd\n")?
        assert reps.len() == 2 && reps[0].contains(r#""replacement":{"text":"<b>"}"#)
        assert reps[1].contains(r#""replacement":{"text":"<c>"}"#)
    }
    // The record split leaves the statistics alone.
    let (_, stats) = cli_run_slice(["-U", "--json", r"\W*"], "ab\ncd\n", "f.txt", true)?
    assert stats.contains(r#""matched_lines":2,"matches":5"#)
}

test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
""")])
'''
open('p2758.py','w',encoding='utf-8',newline='\n').write(s)
