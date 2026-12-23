## Summary

In `-U` (multiline) mode, `bgrep --vimgrep` emits a row for a zero-length submatch at column 1
of a line, where `rg 16.0.0` emits none (its per-match loop skips a match when
`line.start >= match.end`).

## Environment

- `bgrep 0.1.9`, `dev` HEAD `12cb7cf5d3` (Linux x86_64, Blood 0.0.19); still present with
  #2703's patch applied
- reference: ripgrep `16.0.0`

## Reproduction

```sh
printf 'ab\ncd\n' | rg    --no-config -U --vimgrep '\W*'
```
```text
<stdin>:1:2:ab
<stdin>:1:3:ab
<stdin>:2:2:cd
<stdin>:2:3:cd
```

```sh
printf 'ab\ncd\n' | bgrep --no-config -U --vimgrep '\W*'
```
```text
<stdin>:1:1:ab
<stdin>:1:2:ab
<stdin>:1:3:ab
<stdin>:2:2:cd
<stdin>:2:3:cd
```

bgrep has one extra row: `<stdin>:1:1:ab` for the zero-length match at offset 0.

Same extra `:1:1:` row for `-U --vimgrep '\s*'` and `-U --vimgrep 'b\n|'`
(the latter: rg prints `:1:2:ab`, `:2:2:cd`, `:2:3:cd`; bgrep adds `:1:1:ab`).

Note line 2's zero-length match (`submatch start 1 end 1` in the `--json` output, column 2) is
printed by **both** — only a zero-length match at column 1 of a line (offset == line start) is
dropped by rg.

`-U -o`, `-U --json` submatches, plain, `-n`, `-c`, `--count-matches`, `-l` agree on the match
sets for these inputs (the `--json` record grouping is a separate report).

## Where it comes from

`apps/bgrep/output/multiline.blood: emit_multi_vimgrep_block` emits one row per submatch of a
block, including a zero-length submatch sitting at the start of a line. rg's multiline
`--vimgrep` printer iterates matches per line and `break`s out of the line loop when
`line.start() >= m.end()` (crates/printer/src/standard.rs `sink_slow_multi_per_match`), which
drops empty matches that start at the first byte of a line; non-empty matches and empty matches
at later columns are unaffected.
