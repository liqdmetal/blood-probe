# Blood toolchain comparison

Source `f41f0892ae35ed200cbb8bbc991033278bd949d3` on Linux-x86_64.

Each package runs in isolation against each compiler's bundled standard library. Numbers count passing tests in fully passing packages only. A change in count calls for inspection because test identities can differ.

- **Baseline** · blood 0.0.23 (#304e45c1, store vintage #ce5d0f30) · 0/1 packages · 0 passing tests
- **Candidate** · blood 0.0.24 (store vintage #e480e909) · 0/1 packages · 0 passing tests

| Package | Baseline | Candidate | Result |
|---|---:|---:|---|
| rational | error | error | unresolved |

[Machine-readable results and compiler hashes](matrix.json)
