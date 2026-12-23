## Summary

`bgrep -S` (smart case) disagrees with `rg 16.0.0 -S` on patterns whose case information lives
in Unicode/POSIX classes rather than in literals:

1. A pattern with **no literals at all** is folded by `bgrep -S`, but stays case-sensitive in
   `rg -S` (so `\p{Ll}`, `\p{Lowercase}`, `[[:lower:]]`, `[\p{Ll}]` match extra lines in bgrep;
   `\P{Ll}` matches nothing and exits 1 in bgrep where rg matches 4 lines).
2. An **uppercase Unicode property name** makes bgrep case-sensitive, but rg does not treat
   property names as uppercase literals: `-S 'foo\p{Lu}'` is case-insensitive in rg (all four
   `foo`/`FOO` lines match) and case-sensitive in bgrep (`fooA` only).

## Environment

- `bgrep 0.1.9`, built from `dev` HEAD `12cb7cf5d3` (Linux x86_64, Blood 0.0.19)
- reference: ripgrep `16.0.0` (linux x86_64)

## Reproduction

```sh
printf 'fooA\nFOOA\nfooa\nFOOa\nabc\nABC\n' > in.txt
```

| invocation | rg 16.0.0 | bgrep 0.1.9 |
|---|---|---|
| `-S -- '\p{Ll}'` | `fooA`, `fooa`, `FOOa`, `abc` | all 6 lines |
| `-S -- '\p{Lowercase}'` | 4 lines (same as above) | all 6 lines |
| `-S -- '[[:lower:]]'` | 4 lines | all 6 lines |
| `-S -- '[\p{Ll}]'` | 4 lines | all 6 lines |
| `-S -- '\P{Ll}'` | `fooA`, `FOOA`, `FOOa`, `ABC` (rc 0) | rc 1, no output |
| `-S -- 'foo\p{Lu}'` | all 4 `foo*` lines | `fooA` only |

Agreeing controls: `-S '[a-z]'`, `-S 'foo[[:lower:]]'`, `-S 'foo\p{Ll}'`, `-S '\p{Lu}'`,
`-S '[[:upper:]]'`, `-S '(?i)[\p{Lu}]'`.

## Why: ripgrep's smart-case rule

ripgrep does not fold "unless the pattern has an uppercase letter". In `crates/regex/src/config.rs`:

```rust
fn is_case_insensitive(&self, analysis: &AstAnalysis) -> bool {
    if self.case_insensitive { return true; }
    if !self.case_smart { return false; }
    analysis.any_literal() && !analysis.any_uppercase()
}
```

and `AstAnalysis` (`crates/regex/src/ast.rs`) walks the pattern AST:

- `any_literal` is set **only** by `Ast::Literal` and by bracket-class `ClassSetItem::Literal` /
  `ClassSetItem::Range` endpoints (each endpoint goes through `from_ast_literal`).
  `Ast::ClassUnicode` (`\p{..}`, `\pL`), `Ast::ClassPerl` (`\d`, `\w`, `\s`) and
  `ClassSetItem::Ascii` (`[[:lower:]]`, `[[:upper:]]`) do **not** set it.
- `any_uppercase` is set when such a literal character satisfies `char::is_uppercase()`;
  property names, group names and flag letters are never visited.

So for `-S`: fold iff the pattern has at least one literal and none of its literals is
uppercase. `\p{Ll}` has no literals → never folded. `foo\p{Lu}` has the lowercase literal
`foo` and no uppercase literal (the `\p{Lu}` class is not a literal) → folded.

## Where bgrep differs

- `apps/bgrep/pattern.blood`: `regex_has_upper_literal` / `has_upper_literal` scan for uppercase
  characters including inside `\p{…}` / `[[:upper:]]`, and there is no `has_literal` notion at
  all; smart case folds by default when no uppercase is seen.
- `apps/bgrep/matching_tests.blood:1750` ("smart-case disables folding for uppercase properties
  …") encodes the current model:
  `assert argv_opts(["-S", "[\\p{Ll}]"])?.ignore_case`, `-S '[[:lower:]]'` matching both cases,
  `assert !argv_opts(["-S", "foo\\p{Lu}"])?.ignore_case`, etc. Those expectations contradict
  rg 16.0.0 on the inputs above.
- `apps/bgrep/README.md:170`: `-S, --smart-case | Case-insensitive unless the pattern has an
  uppercase letter` — same description.

## Suggested fix

Compute ripgrep's two facts (either in `pattern.blood` or by extending `regex.analyze_runtime`):

- `has_literal`: at least one literal character — outside classes every literal scalar,
  `\xHH` / `\x{…}` / `\uHHHH` / `\U…` escapes, `\Q…\E` text; inside `[...]` every literal or
  range endpoint (nested classes included). Not set by `\p{…}`, `\P{…}`, `[[:posix:]]`,
  `\d \w \s \D \W \S`, group names, flag letters, comments.
- `has_upper_literal`: any of those literals for which `scalar_is_upper_val` is true (the
  existing helper already matches Rust `char::is_uppercase`, i.e. `Lu` only).

Then `ignore_case = case_insensitive || (case_smart && has_literal && !has_upper_literal)`,
and update the tests in `matching_tests.blood:1750-1791` and the README line accordingly.

(For `-F` fixed strings, rg's parser turns every byte into `Ast::Literal`, so `has_literal` is
always true and `has_upper_literal` is just "contains an uppercase character" — the current
behaviour there already agrees.)
