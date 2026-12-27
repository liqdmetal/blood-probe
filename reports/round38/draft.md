# Blood issue drafts

One draft per package with a lost pass or fewer tests. Review before sharing. This command omits raw logs and posts nothing.

## config — lost pass

`config` passed on the baseline compiler (62 tests) but the candidate result is `error`.

- Package: `config`
- Change: lost pass
- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Source revision: `529e10f2d078734694b07af1b0851c4925daae64`
- Platform: Linux-x86_64
- Project: blood
- Standard library: checkout
- Baseline result: pass, 62 passing tests
- Candidate result: error, 43/62 passed, 0 failed, 0 skipped, 19 refused
- Matrix report: original38

Set SRC to the prepared source above, OLD and NEW to the two compiler paths, and OUT to a fresh output directory. Run from the Blood Probe root.

```sh
python3 raw/matrix.py "$SRC" "$OLD" "$NEW" --revision 529e10f2d078734694b07af1b0851c4925daae64 --checkout-std --package config --out "$OUT"
```
