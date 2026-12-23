Verified against a build of `dev` (HEAD `5fe4578751c9`, 2026-12-23T15:27Z), Linux x86_64: `blood load --stage-only .` then `blood build bjq.main` with the v0.0.19 release compiler → `bjq 0.1.2`.

Same 1,300 random regex cases I ran on 0.1.1 (compared against jq 1.8.2):

- 600 global cases (`test`/`match`/`gsub`/`scan`/`splits`, flags `""`, `g`, `i`, `m`, `s`, `ig`, `gm`, `gms`): 0.1.1 → 98 mismatched lines; dev 0.1.2 → **0**.
- 700 non-global cases (`test`/`match`/`capture`/`sub`): 0 mismatches on both.

The minimal repro now agrees with jq:

```sh
$ bjq-dev -nc '"abc" | [match("a|"; "g") | [.offset, .string]]'
[[0,"a"],[1,""],[2,""],[3,""]]
```

Also fixed on dev from the "Also noticed" list in this issue (all checked against jq 1.8.2 Linux, same output/rc):

- lookahead, lookbehind, backreferences and atomic groups are no longer refused — `test` returns the same as jq;
- `split("\\d"; "")` works;
- `-0` and `-0.0` print `0` and `0.0`;
- `1 | ltrimstr("x")` exits 5 like jq;
- `{"x": NaN}` → `{"x": null}`, `Infinity` → `1.7976931348623157e+308`;
- 300- and 1000-deep arrays parse;
- `--stream`, `--seq`, `-a` exist and match jq.

Still different on dev (separate from this issue, no action needed here):

- Case-insensitive matching is still simple folding: `"Straße" | test("strasse"; "i")` → `false` (jq `true`), same for `ﬁ`/`fi` and `ǰ`/`j\u030c`; `ς`/`σ` agrees.
- `[\b]` inside a class is refused (`Regex failure: this escape is refused`).
- `(?P<x>b)` is accepted as a named group, where jq 1.8.2 exits 5.

Looks fixed for 0.1.2 — thanks.
