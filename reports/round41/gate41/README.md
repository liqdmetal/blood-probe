# Blood toolchain comparison

Source `33ccdf857ba85c1cd9b0266b6e4c7141921971c2` on Linux-x86_64.

Each package runs in isolation against the checkout standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.23 (#304e45c1, store vintage #ce5d0f30) · 6/6 packages · 396 passing tests
- **Candidate** · blood 0.0.24 (store vintage #e480e909) · 6/6 packages · 396 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| config | 62 | 62 | same count |
| html | 139 | 139 | same count |
| log | 69 | 69 | same count |
| rational | 21 | 21 | same count |
| toml | 82 | 82 | same count |
| xml | 23 | 23 | same count |

[Machine-readable results and compiler hashes](matrix.json)
