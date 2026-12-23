## Summary

With the `g` flag, when a pattern can match both empty and non-empty, `bjq 0.1.1` skips the
zero-length match at the position right after a non-empty match. jq (Oniguruma) resumes at the end
of a non-empty match (so the empty match there is reported, then it advances by one). The effect
shows up in `match(...; "g")` offsets and in `gsub`, `scan` and `splits` for such patterns.

## Environment

- `bjq 0.1.1` (`bjq-0.1.1-windows-x86_64.zip`, sha256 `4f73790c929e071a7b9dd4f7eec625f840b4d39ed614bacf6ab5cd69fba89ae4`)
- `jq 1.8.2` (`jq-win64.exe`, sha256 `a6fc67fedaf9128a3309a1e2ebb8b986aeccf70122ee46d2cb4849e423f0c627`)
- Windows 11 x64

## Minimal reproduction

```sh
$ bjq -nc '"abc" | [match("a|"; "g") | [.offset, .string]]'
[[0,"a"],[2,""],[3,""]]
$ jq  -nc '"abc" | [match("a|"; "g") | [.offset, .string]]'
[[0,"a"],[1,""],[2,""],[3,""]]
```

The missing `[1,""]` is the position where the non-empty match `"a"` ended. More cases:

| Program | bjq 0.1.1 | jq 1.8.2 |
|---|---|---|
| `"abc" \| [match("a*"; "g") \| [.offset, .string]]` | `[[0,"a"],[2,""],[3,""]]` | `[[0,"a"],[1,""],[2,""],[3,""]]` |
| `"abc" \| [match("b?"; "g") \| [.offset, .string]]` | `[[0,""],[1,"b"],[3,""]]` | `[[0,""],[1,"b"],[2,""],[3,""]]` |
| `"xabc" \| [match("x\|a\|"; "g") \| [.offset, .string]]` | `[[0,"x"],[1,"a"],[3,""],[4,""]]` | `[[0,"x"],[1,"a"],[2,""],[3,""],[4,""]]` |
| `"1a1" \| [match("[0-9]\|"; "g") \| [.offset, .string]]` | `[[0,"1"],[2,"1"]]` | `[[0,"1"],[1,""],[2,"1"],[3,""]]` |
| `"abc" \| gsub("a\|"; "X")` | `"XbXcX"` | `"XXbXcX"` |
| `"abc" \| [scan("a\|")]` | `["a","",""]` | `["a","","",""]` |
| `"abc" \| [splits("a\|")]` | `["","b","c",""]` | `["","","b","c",""]` |

Patterns that cannot match empty (`"aaa" | [match("a|b"; "g") | …]`), and a leading empty match
(`"abc" | [match("b?"; "g") …]` gives `[0,""]`), agree with jq. The divergence is only the position
right after a non-empty match: bjq appears to resume at `end + 1` instead of at `end`.

`bgrep -o 'a*'` and `bgrep -o 'a|'` on `abc` give the same output as `rg -o`, so this looks like
the global-match iteration in `bjq` rather than `pkg/regex` search itself.

## Expected vs actual

- Expected (jq/Oniguruma global rule): after a non-empty match ending at `e`, search resumes at `e`
  and reports the empty match there, then advances one; after an empty match at `e`, resume at `e + 1`.
- Actual: the empty match at `e` is dropped, so `g` offsets and `gsub`/`scan`/`splits` results differ
  from jq for every pattern whose match can be empty.

Checked against the `Unreleased` section of `apps/bjq/CHANGELOG.md` — no entry mentions this.

## Also noticed in the same bjq 0.1.1 vs jq 1.8.2 regex run (separate, not part of the bug above)

- Case-insensitive matching is simple folding, not jq/Oniguruma full folding:
  `"Straße" | test("strasse"; "i")` → `false` (jq `true`); `"\u00df" | test("ss"; "i")` → `false` (jq `true`);
  `"\ufb01" | test("fi"; "i")` → `false` (jq `true`); `"\u01f0" | test("j\u030c"; "i")` → `false` (jq `true`).
  `"ß" | test("ẞ"; "i")` and `"ς" | test("σ"; "i")` agree.
- jq-accepted regex syntax that the pure-Blood engine refuses with exit 5 and `Regex failure: …`:
  `(?=…)`, `(?<=…)`, backreferences `(a)\1`, atomic groups `(?>…)`, `[\b]`. Not listed in bjq's
  `Features & Limits` (which only says "pure-Blood regex").
- `split("\\d"; "")` (jq's 2-argument regex split) → `bjq: compile error: unexpected end of query` (exit 3).
- `(?P<x>b)` is accepted by bjq as a named group; jq 1.8.2 rejects it (`Regex failure: undefined group option`).
