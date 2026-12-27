# Round 43 — Blood 0.0.25 release check

First measurement of **Blood 0.0.25** (published 2026-12-27 06:47 UTC, tag
`427981f4d5a53da52eaa1f70b75170bd23c2de46`), the first release after our
0.0.23 -> 0.0.24 coverage matrix.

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
compiler was run. Both binaries are the store vintage #e480e909 build; the
0.0.24 baseline is the same binary the 0.0.23 -> 0.0.24 gate used.

## Result — all 26 packages, 1,081 tests, no change

```sh
python3 raw/matrix.py /tmp/blood-src-0.0.25 \
  /tmp/blood-0.0.24/blood /tmp/blood-0.0.25/blood \
  --revision 427981f4d5a53da52eaa1f70b75170bd23c2de46 \
  --out matrix --checkout-std --timeout 300
```

| | packages | passing tests | exit |
|---|---:|---:|---:|
| blood 0.0.24 | 26/26 | 1,081 | 0 |
| blood 0.0.25 | 26/26 | 1,081 | 0 |

Every package identical in status and count:

| Package | 0.0.24 | 0.0.25 | Package | 0.0.24 | 0.0.25 |
|---|---:|---:|---|---:|---:|
| arrow | 41 | 41 | metrics | 34 | 34 |
| bitmap | 25 | 25 | motion | 37 | 37 |
| blas | 8 | 8 | msgpack | 59 | 59 |
| cache | 77 | 77 | noise | 33 | 33 |
| cbor | 48 | 48 | pool | 17 | 17 |
| color | 37 | 37 | ratelimit | 47 | 47 |
| config | 60 | 60 | rational | 18 | 18 |
| decimal | 14 | 14 | semver | 13 | 13 |
| fuzzy | 20 | 20 | sketch | 40 | 40 |
| graph | 38 | 38 | timeline | 33 | 33 |
| html | 138 | 138 | toml | 79 | 79 |
| log | 65 | 65 | trie | 38 | 38 |
| math | 40 | 40 | xml | 22 | 22 |

[Machine-readable results and compiler hashes](matrix.json) ·
[generated table](matrix-README.md) ·
[six-package gate subset](gate43/README.md).


## The three never-probed apps

Run on the same 0.0.25 toolchain from the workspace root, headless:

| App | Tests | Result |
|---|---:|---|
| bterm | 149 | pass |
| blood-sd | 61 | pass |
| blood-loc | 45 | pass |

No display, TTY, network or GPU was needed. [Full note](apps.md) ·
[machine-readable](apps.json). First measurement of all three — they are
counted outside the 26-package matrix above.


## New-project trials (local models, 0.0.25)

| Project | Commit | Build | Own tests | Verdict |
|---|---|---|---|---|
| hashgraph-online/blood-scanner | 2101f955 | built with 0.0.25, 2,712,808 B | 259/259 | watch |
| 0xkernveil/BloodDB | 809feab2 | built with 0.0.25, 1,270,136 B | native 31/31, python 150/150, 3 conformance seeds | integrate-candidate |

Measured on the same 0.0.25 toolchain. [blood-scanner](trials/blood-scanner.md) ·
[BloodDB](trials/blooddb.md).


## Filed issues re-checked on 0.0.25

| Issue | Result |
|---|---|
| 03 bjq global empty match | **fixed** — all five repros now match jq |
| 05 bjq walk eager (object) | **fixed** — `{"a":5}` rc 0, same as jq |
| 06 bjq short datetime arrays | **still reproduces** — rc 5 |
| 07 bjq empty strftime format | **still reproduces** — rc 5 |
| 22 bawk2 missing field compare | **still reproduces** — `1 1 1 0 1 1` vs gawk `0 0 0 1 1 1` |
| 26 bsqlite negative zero | **fixed** — `0 integer`, matches sqlite |
| 27 bsqlite FTS5 empty phrase | **fixed** — `r 1`, `s 1` |
| 28 bsqlite date rounding | **fixed** — `26.287 36.614 19.703 49.262` |
| 15 bgrep smart case | **still reproduces** — `\p{Ll}` 6 lines vs rg 4 |
| 18 bmd loose list raw HTML | **still reproduces** — still tight |
| 13 btoml tagged exit code | **fixed** — invalid input rc 1 (was 2) |
| 14 bmd GFM autolink | **still reproduces** — escaped email + `<` URL cases unchanged |
| 16 bgrep -U json grouping | **still reproduces** — 1 record spanning 2 lines |
| 17 bgrep -U vimgrep empty | **still reproduces** — extra `:1:1:` row |
| 29 bgrep auto named boundary | **fixed** — auto/hybrid now match `foo` |
| 24 yaml anchored flow key | **fixed** — parses, alias resolves |
| 25 yaml property without space | **fixed** — all five now refused |

Package suites stay green: pkg/grammar 136, pkg/git 116, pkg/sketch 40,
pkg/graph 38 (330 tests, 0 failed). [Full note](issues-recheck.md).

## What this does and does not say

- It says 0.0.25 compiles and runs every packaged library with the checkout
  standard library exactly as 0.0.24 did: same status, same counts, 1,081
  tests, exit 0.
- **It does not prove the compiler is bug-free** — only that nothing in this
  test corpus moved. The release notes claim five regression fixes (loop-body
  `view_escapes` #8147, cold-check speed #8148, `test_caps` for `test_deps`
  derives #8143, LLVM/ThinLTO cold trap-section globals #8352); those paths may
  not be covered by these 26 packages.
- Counts are not comparable with round41 (396 tests on six packages): that run
  compiled a pinned fork revision, this one the tag's own source. Both arms
  here see the same tree, so the comparison is internally fair.
- Not run on 0.0.25: the remaining filed issues in `issues/` (17 of 55 checked so far).

## Next

1. Re-check the remaining filed issues against 0.0.25 (17 of 55 done: 9 fixed, 8 reproduce).
2. Probe `bterm`, `blood-sd`, `blood-loc` on 0.0.25.
3. Re-run the community pilots (BloodMotion, Blood AWS, Blood Browser) on 0.0.25.
