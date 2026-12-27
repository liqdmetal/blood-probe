# Blood package coverage index

Coverage counts fully passing packages within each snapshot. Parentheses show passing tests or, for partial results, passes over selected tests. Snapshots overlap and should be read separately.

## blood

### [confirm33](round33/confirm33/matrix.json) · `a0b3bda3032c510e133a27a6636dea9967db1e28` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 3/3 packages · candidate 3/3 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| rational | pass (21) | pass (21) |
| config | pass (62) | pass (62) |
| log | pass (68) | pass (68) |

### [control33](round33/control33/matrix.json) · `529e10f2d078734694b07af1b0851c4925daae64` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 3/3 packages · candidate 2/3 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| rational | pass (21) | pass (21) |
| config | pass (62) | error |
| log | pass (68) | pass (68) |

### [round33](round33/matrix.json) · `529e10f2d078734694b07af1b0851c4925daae64` · Linux-x86_64 · bundled standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 23/26 packages · candidate 25/26 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| arrow | pass (42) | pass (42) |
| bitmap | pass (27) | pass (27) |
| blas | pass (10) | pass (10) |
| cache | pass (79) | pass (79) |
| cbor | pass (50) | pass (50) |
| color | pass (40) | pass (40) |
| config | load error | pass (62) |
| decimal | pass (16) | pass (16) |
| fuzzy | pass (22) | pass (22) |
| graph | pass (39) | pass (39) |
| html | pass (139) | pass (139) |
| log | error | pass (68) |
| math | pass (43) | pass (43) |
| metrics | pass (35) | pass (35) |
| motion | pass (41) | pass (41) |
| msgpack | pass (61) | pass (61) |
| noise | pass (34) | pass (34) |
| pool | pass (21) | pass (21) |
| ratelimit | pass (49) | pass (49) |
| rational | error | error |
| semver | pass (14) | pass (14) |
| sketch | pass (45) | pass (45) |
| timeline | pass (36) | pass (36) |
| toml | pass (82) | pass (82) |
| trie | pass (40) | pass (40) |
| xml | pass (23) | pass (23) |

### [bundled37](round37/bundled37/matrix.json) · `f41f0892ae35ed200cbb8bbc991033278bd949d3` · Linux-x86_64 · bundled standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 0/1 packages · candidate 0/1 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| rational | error | error |

### [gate37](round37/gate37/matrix.json) · `f41f0892ae35ed200cbb8bbc991033278bd949d3` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 6/6 packages · candidate 6/6 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| html | pass (139) | pass (139) |
| xml | pass (23) | pass (23) |
| rational | pass (21) | pass (21) |
| config | pass (62) | pass (62) |
| log | pass (68) | pass (68) |
| toml | pass (82) | pass (82) |

### [original38](round38/original38/matrix.json) · `529e10f2d078734694b07af1b0851c4925daae64` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 1/1 packages · candidate 0/1 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| config | pass (62) | error (43/62) |

### [patched38](round38/patched38/matrix.json) · `a0b3bda3032c510e133a27a6636dea9967db1e28` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 1/1 packages · candidate 1/1 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| config | pass (62) | pass (62) |

### [gate41](round41/gate41/matrix.json) · `33ccdf857ba85c1cd9b0266b6e4c7141921971c2` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 6/6 packages · candidate 6/6 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| html | pass (139) | pass (139) |
| xml | pass (23) | pass (23) |
| config | pass (62) | pass (62) |
| log | pass (69) | pass (69) |
| rational | pass (21) | pass (21) |
| toml | pass (82) | pass (82) |

### [gate43](round43/gate43/matrix.json) · `427981f4d5a53da52eaa1f70b75170bd23c2de46` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.24 (store vintage #e480e909)
- Candidate compiler: blood 0.0.25 (store vintage #e480e909)
- Package coverage: baseline 6/6 packages · candidate 6/6 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| config | pass (60) | pass (60) |
| html | pass (138) | pass (138) |
| log | pass (65) | pass (65) |
| rational | pass (18) | pass (18) |
| toml | pass (79) | pass (79) |
| xml | pass (22) | pass (22) |

### [round43](round43/matrix.json) · `427981f4d5a53da52eaa1f70b75170bd23c2de46` · Linux-x86_64 · checkout standard library

- Baseline compiler: blood 0.0.24 (store vintage #e480e909)
- Candidate compiler: blood 0.0.25 (store vintage #e480e909)
- Package coverage: baseline 26/26 packages · candidate 26/26 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| arrow | pass (41) | pass (41) |
| bitmap | pass (25) | pass (25) |
| blas | pass (8) | pass (8) |
| cache | pass (77) | pass (77) |
| cbor | pass (48) | pass (48) |
| color | pass (37) | pass (37) |
| config | pass (60) | pass (60) |
| decimal | pass (14) | pass (14) |
| fuzzy | pass (20) | pass (20) |
| graph | pass (38) | pass (38) |
| html | pass (138) | pass (138) |
| log | pass (65) | pass (65) |
| math | pass (40) | pass (40) |
| metrics | pass (34) | pass (34) |
| motion | pass (37) | pass (37) |
| msgpack | pass (59) | pass (59) |
| noise | pass (33) | pass (33) |
| pool | pass (17) | pass (17) |
| ratelimit | pass (47) | pass (47) |
| rational | pass (18) | pass (18) |
| semver | pass (13) | pass (13) |
| sketch | pass (40) | pass (40) |
| timeline | pass (33) | pass (33) |
| toml | pass (79) | pass (79) |
| trie | pass (38) | pass (38) |
| xml | pass (22) | pass (22) |

## blood-browser

### [round35](round35/matrix.json) · `7de0bf2d81da4c5505af7010505c4ca4ab850599` · Linux-x86_64 · bundled standard library

- Baseline compiler: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)
- Candidate compiler: blood 0.0.24 (store vintage #e480e909)
- Package coverage: baseline 5/5 packages · candidate 5/5 packages

| Package | Baseline | Candidate |
|---|---:|---:|
| base | pass (3) | pass (3) |
| dom | pass (10) | pass (10) |
| unorm | pass (4) | pass (4) |
| html | pass (33) | pass (33) |
| css | pass (266) | pass (266) |
