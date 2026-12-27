# Blood Browser package comparison

Source `7de0bf2d81da4c5505af7010505c4ca4ab850599` on Linux-x86_64.

Each package runs in isolation against each compiler's bundled standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

HTML uses a local copy of XML at `37743b769c9addf5c6ed0357caede6d6e8979992` in the temporary workspace. This tests selected packages only.

- **Baseline** · blood 0.0.23 (#304e45c1, store vintage #ce5d0f30) · 5/5 packages · 316 passing tests
- **Candidate** · blood 0.0.24 (store vintage #e480e909) · 5/5 packages · 316 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| base | 3 | 3 | same count |
| css | 266 | 266 | same count |
| dom | 10 | 10 | same count |
| html | 33 | 33 | same count |
| unorm | 4 | 4 | same count |

[Machine-readable results and compiler hashes](matrix.json)
