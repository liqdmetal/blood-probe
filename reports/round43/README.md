# Round 43 — Blood 0.0.25 release check

First measurement of **Blood 0.0.25** (published 2026-12-27 06:47 UTC, tag
`427981f4d5a53da52eaa1f70b75170bd23c2de46`), the first release since our
0.0.19 sweep and the first after the 0.0.23 -> 0.0.24 coverage matrix.

Read-only. Nothing pushed. Source tree: the GitHub tag archive for v0.0.25
(`codeload.github.com/anomalyco/blood/tar.gz/refs/tags/v0.0.25`, 91 `pkg`
directories, 25 `apps`); the source revision passed to the matrix is the tag
commit itself.

## Toolchain

| | version | sha256 |
|---|---|---|
| Baseline | blood 0.0.24 (store vintage #e480e909) | `d3a0e24a5fc91c127fc4adf8ea4be7aa233795ffec217e6ed886522de62c35c9` |
| Candidate | blood 0.0.25 (store vintage #e480e909) | `1b4f8035447afe307ce1c48239579948ddab8b0014e09f44661e7eafd63192de` |

The 0.0.25 linux-x86_64 archive (`blood-0.0.25-linux-x86_64.tar.gz`, 140,098,080
bytes) matched its published GitHub digest
`0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84` before the
compiler was run. Both binaries are the store vintage #e480e909 build. The
0.0.24 baseline is the same binary the 0.0.23 -> 0.0.24 gate used.

## Result

Command (from the probe root, `--checkout-std`, six isolated packages):

```sh
python3 raw/matrix.py /tmp/blood-src-0.0.25 \
  /tmp/blood-0.0.24/blood /tmp/blood-0.0.25/blood \
  --revision 427981f4d5a53da52eaa1f70b75170bd23c2de46 \
  --out gate43 --checkout-std --timeout 240 \
  --package config --package html --package log \
  --package rational --package toml --package xml
```

Both compilers: **6/6 packages, 382 passing tests, 0 failed, exit 0.**

| Package | 0.0.24 | 0.0.25 | Result |
|---|---:|---:|---|
| config | 60 | 60 | same count |
| html | 138 | 138 | same count |
| log | 65 | 65 | same count |
| rational | 18 | 18 | same count |
| toml | 79 | 79 | same count |
| xml | 22 | 22 | same count |

[Machine-readable results and compiler hashes](gate43/matrix.json).

## What this does and does not say

- It says 0.0.25 compiles and runs the six gate packages with the checkout
  standard library exactly as 0.0.24 did, with no count change on any package.
- **Do not compare the per-package counts to round41.** Round 41 ran a pinned
  fork revision and reported 396 tests (config 62, html 139, log 69, rational
  21, toml 82, xml 23). This run compiles the v0.0.25 tag's own source, whose
  test files differ by six tests. The 382-vs-396 difference is the source tree,
  not the compiler: both arms of this run see the same tree.
- Only these six packages were run. The other 20 of 26 and the three never
  probed apps (`bterm`, `blood-sd`, `blood-loc`) are still unmeasured on 0.0.25.
- The 55 filed issues in `issues/` were not re-run against 0.0.25 in this
  round; the release notes say five regressions were fixed (loop-body
  `view_escapes` #8147, cold-check speed #8148, `test_caps` for `test_deps`
  derives #8143, LLVM/ThinLTO cold trap-section globals #8352).

## Next

1. Full 26-package matrix on 0.0.25 (omit the `--package` flags).
2. Re-run the `raw/*.py` differential probes against 0.0.25 for the 55 issues.
3. Probe `bterm`, `blood-sd`, `blood-loc` — the three apps never probed.
