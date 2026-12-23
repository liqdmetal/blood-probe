## Summary

In `-U` (multiline) mode, `bgrep --json` emits **one `match` record whose `lines.text` spans
several lines** when separate matches land on consecutive lines, where `rg 16.0.0` emits one
record per line. The matches themselves are identical; only the record splitting differs.

This is independent of #2703 (`-U -o` extra blank lines, which its proposed patch fixes — the
cases below are with that patch applied).

## Environment

- `bgrep 0.1.9`, `dev` HEAD `12cb7cf5d3` (Linux x86_64, Blood 0.0.19); same on `dev` + #2703's
  patch (`apps/bgrep/output/multiline.blood`)
- reference: ripgrep `16.0.0`

## Reproduction

```sh
printf 'ab\ncd\n' | rg    --no-config -U --json '\W*' | grep '"type":"match"'
printf 'ab\ncd\n' | bgrep --no-config -U --json '\W*' | grep '"type":"match"'
```

`rg 16.0.0` — two records, one per line:

```json
{"type":"match","data":{"lines":{"text":"ab\n"},"line_number":1,"absolute_offset":0,
  "submatches":[{"start":0,"end":0},{"start":1,"end":1},{"start":2,"end":3}]}}
{"type":"match","data":{"lines":{"text":"cd\n"},"line_number":2,"absolute_offset":3,
  "submatches":[{"start":1,"end":1},{"start":2,"end":3}]}}
```

`bgrep` — one record covering both lines:

```json
{"type":"match","data":{"lines":{"text":"ab\ncd\n"},"line_number":1,"absolute_offset":0,
  "submatches":[{"start":0,"end":0},{"start":1,"end":1},{"start":2,"end":3},
                {"start":4,"end":4},{"start":5,"end":6}]}}
```

Same pattern for:

| invocation | rg records `(line_number, lines.text, submatches)` | bgrep records |
|---|---|---|
| `-U --json '\s*'` | `(1,"ab\n",[(0,0),(1,1),(2,3)])`, `(2,"cd\n",[(1,1),(2,3)])` | `(1,"ab\ncd\n",[(0,0),(1,1),(2,3),(4,4),(5,6)])` |
| `-U --json '\w+\n|x*'` | `(1,"ab\n",[(0,3)])`, `(2,"cd\n",[(0,3)])` | `(1,"ab\ncd\n",[(0,3),(3,6)])` |
| `-U --json 'b\n\|'` | `(1,"ab\n",[(0,0),(1,3)])`, `(2,"cd\n",[(1,1),(2,2)])` | `(1,"ab\ncd\n",[(0,0),(1,3),(4,4),(5,5)])` |

What `rg` keeps together:

- a single match that spans lines → one record with multi-line `lines.text` (e.g.
  `printf 'ab\ncd\n' | rg -U --json 'b\ncd'` → `lines.text = "ab\ncd\n"`); bgrep agrees here;
- everything else → one record per line: a record covers the line(s) of one match, and matches
  whose spans end on a line terminator do not pull the next line into the same record.

Plain output, `-n`, `-c`, `--count-matches` and `-l` agree for all of these.

## Where it comes from

- `apps/bgrep/search/multiline.blood`: `regex_span_opens_next_line` / `MSpan.opens_next`
  ("whether an empty match sits right after a `\n`-ending span, so the next line stays matched")
  folds the next line into the same block, and `multi_emit` emits that block as one record.
- `apps/bgrep/output/multiline.blood`: `emit_multi_json_block` documents the intent as "a run of
  adjacent lines holding spans is one record … matching `rg -U --json`". For separate matches on
  consecutive lines (in particular after a match that consumed the terminator) rg emits one
  record per line, so the run should be split at line boundaries unless a single span crosses
  the boundary.
