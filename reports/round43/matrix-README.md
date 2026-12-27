# Blood toolchain comparison

Source `427981f4d5a53da52eaa1f70b75170bd23c2de46` on Linux-x86_64.

Each package runs in isolation against the checkout standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.24 (store vintage #e480e909) · 26/26 packages · 1,081 passing tests
- **Candidate** · blood 0.0.25 (store vintage #e480e909) · 26/26 packages · 1,081 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| arrow | 41 | 41 | same count |
| bitmap | 25 | 25 | same count |
| blas | 8 | 8 | same count |
| cache | 77 | 77 | same count |
| cbor | 48 | 48 | same count |
| color | 37 | 37 | same count |
| config | 60 | 60 | same count |
| decimal | 14 | 14 | same count |
| fuzzy | 20 | 20 | same count |
| graph | 38 | 38 | same count |
| html | 138 | 138 | same count |
| log | 65 | 65 | same count |
| math | 40 | 40 | same count |
| metrics | 34 | 34 | same count |
| motion | 37 | 37 | same count |
| msgpack | 59 | 59 | same count |
| noise | 33 | 33 | same count |
| pool | 17 | 17 | same count |
| ratelimit | 47 | 47 | same count |
| rational | 18 | 18 | same count |
| semver | 13 | 13 | same count |
| sketch | 40 | 40 | same count |
| timeline | 33 | 33 | same count |
| toml | 79 | 79 | same count |
| trie | 38 | 38 | same count |
| xml | 22 | 22 | same count |

[Machine-readable results and compiler hashes](matrix.json)
