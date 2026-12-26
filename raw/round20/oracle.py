"""Generate a differential test from an unmodified fuzzy_query.blood."""
from pathlib import Path
import sys

src = Path(sys.argv[1]).read_text(encoding="utf-8")
start = src.index("pub fn parse_query_token(")
end = src.index("\n}", start) + 2
print("namespace fuzzy\n")
print(src[start:end].replace("pub fn parse_query_token", "priv fn original_parse_token"))
print(r'''
test "marked terms match decode-first behavior" (seed: u64) {
    let t = std.tape.fresh(seed)
    let syms: [str; 10] = ["a", "!", "^", "'", "$", "\\", "\\ ", " ", "é", "🦀"]
    for _ in 0u64..1000u64 {
        let query: str = ""
        let n = t.pick(32)
        for _ in 0u64..n { query.push(syms[t.pick(syms.len())]) }
        for mode in [QueryMode.Fuzzy, .Exact] {
            let at = 0u64
            let expected: Vec<Term> = []
            while next_query_token(query, at) is .Some(tok) {
                if original_parse_token(query, tok, mode) is .Some(term) {
                    expected.push(move term)
                }
                at = tok.end
            }
            assert_terms("decode-first", query, mode, expected.view_of())
        }
    }
}''')
