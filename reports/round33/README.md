# Blood toolchain comparison

Source `529e10f2d078734694b07af1b0851c4925daae64` on Linux-x86_64.

Each package runs in isolation against each compiler's bundled standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.23 (#304e45c1, store vintage #ce5d0f30) · 23/26 packages · 988 passing tests
- **Candidate** · blood 0.0.24 (store vintage #e480e909) · 25/26 packages · 1,118 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| config | load error | 62 | new pass |
| log | error | 68 | new pass |
| rational | error | error | unresolved |
| arrow | 42 | 42 | same count |
| bitmap | 27 | 27 | same count |
| blas | 10 | 10 | same count |
| cache | 79 | 79 | same count |
| cbor | 50 | 50 | same count |
| color | 40 | 40 | same count |
| decimal | 16 | 16 | same count |
| fuzzy | 22 | 22 | same count |
| graph | 39 | 39 | same count |
| html | 139 | 139 | same count |
| math | 43 | 43 | same count |
| metrics | 35 | 35 | same count |
| motion | 41 | 41 | same count |
| msgpack | 61 | 61 | same count |
| noise | 34 | 34 | same count |
| pool | 21 | 21 | same count |
| ratelimit | 49 | 49 | same count |
| semver | 14 | 14 | same count |
| sketch | 45 | 45 | same count |
| timeline | 36 | 36 | same count |
| toml | 82 | 82 | same count |
| trie | 40 | 40 | same count |
| xml | 23 | 23 | same count |

[Machine-readable results and compiler hashes](matrix.json)
