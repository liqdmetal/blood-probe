# Blood toolchain comparison

Source `a0b3bda3032c510e133a27a6636dea9967db1e28` on Linux-x86_64.

Each package runs in isolation against the checkout standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.23 (#304e45c1, store vintage #ce5d0f30) · 3/3 packages · 151 passing tests
- **Candidate** · blood 0.0.24 (store vintage #e480e909) · 3/3 packages · 151 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| config | 62 | 62 | same count |
| log | 68 | 68 | same count |
| rational | 21 | 21 | same count |

[Machine-readable results and compiler hashes](matrix.json)
