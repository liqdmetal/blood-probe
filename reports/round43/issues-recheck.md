# Round 43 — do the filed issues still reproduce on Blood 0.0.25?

Read-only re-check. Source tree `/tmp/blood-src-0.0.25` (v0.0.25 tag), compiler
`/tmp/blood-0.0.25/blood` (sha256 `1b4f8035…`, version `blood 0.0.25 (store
vintage #e480e909)`). Reference binaries on the box: `jq-1.7`, `gawk 5.2.1`,
python `sqlite3` 3.45.1 (the filed issues cite jq 1.8.2 / SQLite 3.55.0 —
noted per row). Nothing pushed.

## 1. Package suites (stay green)

| Suite | Command | Result |
|---|---|---:|
| pkg/grammar | `blood test pkg/grammar` | 136/136, rc 0 |
| pkg/git | `blood test pkg/git` | 116/116, rc 0 |
| pkg/sketch | `blood test pkg/sketch` | 40/40, rc 0 |
| pkg/graph | `blood test pkg/graph` | 38/38, rc 0 |
| pkg/md | `blood test pkg/md` | 146/146, rc 0 |
| pkg/regex | `blood test pkg/regex` | 443/443, rc 0 |
| pkg/yaml | `blood test pkg/yaml` | 31/31, rc 0 |
| pkg/lua | `blood test pkg/lua` | 63/63, rc 0 |
| pkg/svg | `blood test pkg/svg` | 98/98, rc 0 |

**1,111 tests, 0 failures** across the nine packages the filed patches touch (grammar 136, git 116, sketch 40, graph 38, md 146, regex 443, yaml 31, lua 63, svg 98).

## 2. Apps built from the 0.0.25 source and re-run

| App | Binary | Bytes | Version |
|---|---|---:|---|
| bjq | `/tmp/bjq-0025` | 3,866,992 | bjq 0.1.2 |
| bawk2 | `/tmp/bawk2-0025` | 2,772,088 | bawk 0.2.0 |
| bsqlite | `/tmp/bsqlite-0025` | 5,354,608 | bsqlite 0.1.0 |
| bgrep | `/tmp/bgrep-0025` | 3,912,424 | bgrep 0.1.9 |
| bmd | `/tmp/bmd-0025` | 1,121,120 | bmd 0.1.0 |
| bfd | `/tmp/bfd-0025` | 2,386,088 | — |

## 3. Results, issue by issue

| Issue | Tool | Filed behaviour | On 0.0.25 | Verdict |
|---|---|---|---|---:|
| 03 | bjq | `match("a|";"g")` skips the empty match at the end of a non-empty one | `[[0,"a"],[1,""],[2,""],[3,""]]`; `gsub` `"XXbXcX"`; `scan` `["a","","",""]`; `splits` `["","","b","c",""]` | **fixed** |
| 05 | bjq | `walk` eager: later generator error raised instead of first value | object `{"a":1}` → `{"a":5}` rc 0, same as jq; array/scalar error as jq 1.7 does | **fixed** (object case) |
| 06 | bjq | short datetime arrays fail | `[2024,2,15] \| strftime` rc 5 `requires parsed datetime inputs`; `mktime`, `[] \| strftime` rc 5 | **still reproduces** |
| 07 | bjq | empty format rejects | `0 \| strftime("")` rc 5 `unknown system failure`; `strflocaltime("")` rc 5 | **still reproduces** |
| 22 | bawk2 | missing field vs number compare | form 1: `1 1 1 0 1 1` (gawk `0 0 0 1 1 1`); form 2: `1 1 1` (gawk `0 0 0`) | **still reproduces** |
| 26 | bsqlite | `-a` on 0.0 leaves negative zero | both statements `0 integer`, matches sqlite | **fixed** |
| 27 | bsqlite | FTS5 phrase with only `"-"` drops rows | `r 1`, `s 1` — matches expected | **fixed** |
| 28 | bsqlite | date rounding | strftime `%f` → `26.287 36.614 19.703 49.262` (matches expected); julianday → `2487256.9570662039 530542.50494388887` | **fixed** (strftime); 2nd julianday matches local sqlite 3.45.1 `…88887`, not the filed 3.55.0 `…83101` |
| 15 | bgrep | `-S` folds patterns with no literals | `\p{Ll}` 6 lines (rg 4), `\p{Lowercase}` 6, `\P{Ll}` rc 1 / 0 lines (rg 4 lines rc 0), `foo\p{Lu}` 1 line (rg 4) | **still reproduces** |
| 18 | bmd | list with unterminated HTML opener renders tight | `<ol><li><style>\n\n</li><li>bar</li></ol>` — still tight | **still reproduces** |
| 13 | btoml | `--tagged` exits 2 on invalid input, toml-test wants 1 | invalid input rc **1**, valid rc 0, stderr `btoml: <stdin>:1:5: expected a value (byte 4)` | **fixed** |
| 14 | bmd | `--gfm` autolink diverges on escaped email chars and `<` before URL | `a\_b@c.de` → `<p>a_<a href="mailto:b@c.de">b@c.de</a></p>`; `foo\+@bar.example.com` not linked; `<https://foo.bar/baz bim>` → `&lt;https://...&gt;`; `foo <https://x.y` → `foo &lt;https://x.y`; control plain URL autolinks correctly | **still reproduces** |
| 16 | bgrep | `-U --json` one match record spanning lines | 1 match record, `lines.text` = `ab\ncd\n` | **still reproduces** |
| 17 | bgrep | `-U --vimgrep` extra `:1:1:` row | five rows `<stdin>:1:1:ab` .. `<stdin>:2:3:cd` | **still reproduces** |
| 29 | bgrep | `--engine auto` on `\b{start}foo` gives nothing | default, auto and hybrid all print `foo` rc 0 | **fixed** |
| 24 | yaml | alias in anchored flow key: `&a
&b [*a] : v` -> `ERR 2:5 undefined alias` | now parses (`+MAP &a`, `+SEQ [] &b`, `=ALI *a`), no error; second form emits `+MAP &a` before the seq | **fixed** |
| 25 | yaml | property without space accepted | all five now refused: `!t[a]`, `&a[a]`, `[&a{b: c}]`, `!<x>[a]` -> `expected whitespace after property`; `!<x>"a"` -> `expected whitespace after verbatim tag` | **fixed** |

## 4. Notes

- Issue 13's/14's bmd GFM autolink case and bfd 04 (Windows path separator) were
  not re-run: 04 needs Windows, and the bfd binary was built but not exercised.
- Issues 35-37 (lua), 38-40 (grammar), 41-42 (git), 43-48 (svg), 49 (sketch),
  50 (graph), 51 (http2) each ship their own test program (`apps/luarun`,
  `apps/svgpx`, …) that is not in the 0.0.25 tree; only their package suites
  were run (section 1). The source greps showed the patch target code present
  and unchanged in shape for 41 (`SortOrder.Topo` still sorts by committer
  time) and 51 (`settings_ack` still not referenced in `pkg/http/h2/recv.blood`).
- Source check carries no weight: where the source still matches the filed text
  (41, 51) the issue should be assumed live until its own repro is run.
- Blood 0.0.25 built every app above from source in 30 s or less; 25 apps in the
  tree, all six built clean.
