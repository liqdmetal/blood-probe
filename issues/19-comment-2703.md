Confirmed: your patch fixes every `-U -o` divergence our fuzzing found, not just the two repro
cases in the report.

I applied `0f59f43e70eb72f1f490f4ec791ad6397a706c04` (apps/bgrep/output/multiline.blood +
output_tests.blood) on `dev` HEAD `12cb7cf5d3` with Blood 0.0.19 and rebuilt `bgrep`
(Linux x86_64), then re-ran a differential table against `rg 16.0.0` on `printf 'ab\ncd\n'`:

| `-U -o` pattern | rg 16.0.0 | bgrep before patch | bgrep with your patch |
|---|---|---|---|
| `\W*` | *(none)* | `\n\n\n` | same |
| `\s*` | *(none)* | `\n\n\n` | same |
| `$` | *(none)* | `\n\n` | same |
| `(\W)*$` | *(none)* | `\n` | same |
| `[^ab]*` | `cd\n` | `\n\ncd\n` | same |
| `\ncd\|` | `cd\n` | `\n\ncd\n` | same |
| `b\n\|` | `b\n` | `\nb\n\n\n` | same |
| `[^cd]*` | `ab\n` | `ab\n\n` | same |
| `x*`, `b\|x*`, `\w+\n\|x*` | — | same already | same |

(`same` = byte-identical to rg, rc and stdout. `-U -c` / `-U --count-matches '\W*'` = 5 in both
before and after.)

Two related `-U` emission differences survive with the patch applied; I filed them separately
so this one can stay scoped to `-o`:

- `-U --json` record grouping (consecutive lines merged into one `match` record where rg emits
  one per line) — #new-json
- `-U --vimgrep` emits an extra `:1:1:` row for a zero-length submatch at column 1 — #new-vimgrep

Also, unrelated to `-U`: `bgrep -S` disagrees with `rg -S` on literal-free patterns
(`\p{Ll}`, `[[:lower:]]`) and uppercase property names (`foo\p{Lu}`) — #new-smartcase
