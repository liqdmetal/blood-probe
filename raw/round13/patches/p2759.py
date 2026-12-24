import sys
R=sys.argv[1]
def sub(path, pairs):
    s=open(R+path,encoding='utf-8').read()
    for a,b in pairs:
        assert s.count(a)==1,(path,a[:70],s.count(a))
        s=s.replace(a,b)
    open(R+path,'w',encoding='utf-8').write(s)
sub('/apps/bgrep/output/multiline.blood',[
('''/// Emits `--vimgrep` output for a multiline block: one `path:line:col:first_line_text` row per submatch.
''','''/// Emits `--vimgrep` output for a multiline block: one `path:line:col:first_line_text` row per
/// submatch. An empty match at the first byte of a line covers no part of it and gets no row,
/// matching `rg -U --vimgrep`; the match still counts.
'''),
('''        let ls: u64 = line_begin(chunk, sm.start)
        let nl: u64 = std.bytes.find_byte(chunk, ls, chunk.len, NL)
''','''        let ls: u64 = line_begin(chunk, sm.start)
        if (opts.replace is Option.None) && sm.end == ls { continue }
        let nl: u64 = std.bytes.find_byte(chunk, ls, chunk.len, NL)
''')])
sub('/apps/bgrep/output_tests.blood',[('''test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
''','''test "-U --vimgrep prints no row for an empty match at the first byte of a line" {
    let rows: [(str, str)] = [
        (r"\\W*", "f.txt:1:2:ab\\nf.txt:1:3:ab\\nf.txt:2:2:cd\\nf.txt:2:3:cd\\n"),
        (r"\\s*", "f.txt:1:2:ab\\nf.txt:1:3:ab\\nf.txt:2:2:cd\\nf.txt:2:3:cd\\n"),
        (r"b\\n|", "f.txt:1:2:ab\\nf.txt:2:2:cd\\nf.txt:2:3:cd\\n"),
        ("$", "f.txt:1:3:ab\\nf.txt:2:3:cd\\n"),
        ("^", ""),
    ]
    for (pat, want) in rows {
        let (hit, out) = cli_run_slice(["-U", "--vimgrep", pat.clone()], "ab\\ncd\\n", "f.txt", true)?
        assert hit.matched && out == want
    }
    // A pattern that cannot match `\\n` is searched line by line, where the row stays.
    let (_, by_line) = cli_run_slice(["-U", "--vimgrep", "x*"], "ab\\n", "f.txt", true)?
    assert by_line == "f.txt:1:1:ab\\nf.txt:1:2:ab\\nf.txt:1:3:ab\\n"
    // A non-empty match at column 1 and the terminator of an empty line keep theirs.
    let (_, kept) = cli_run_slice(["-U", "--vimgrep", r"a|\\n"], "ab\\n\\n", "f.txt", true)?
    assert kept == "f.txt:1:1:ab\\nf.txt:1:3:ab\\nf.txt:2:1:\\n"
}

test "multiline output keeps shown and JSON paths across match, context, replace, and JSON" {
''')])
