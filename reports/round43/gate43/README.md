# Blood toolchain comparison

Source `427981f4d5a53da52eaa1f70b75170bd23c2de46` on Linux-x86_64.

Each package runs in isolation against the checkout standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.24 (store vintage #e480e909) · 6/6 packages · 382 passing tests
- **Candidate** · blood 0.0.25 (store vintage #e480e909) · 6/6 packages · 382 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| config | 60 | 60 | same count |
| html | 138 | 138 | same count |
| log | 65 | 65 | same count |
| rational | 18 | 18 | same count |
| toml | 79 | 79 | same count |
| xml | 22 | 22 | same count |

[Machine-readable results and compiler hashes](matrix.json)
