# Blood fix verification

Original `529e10f2d078734694b07af1b0851c4925daae64`

Follow-up `a0b3bda3032c510e133a27a6636dea9967db1e28`

Linux-x86_64 with the checkout standard library. Both runs used the same compiler binaries in the same order.

| Package | Original baseline | Original candidate | Follow-up baseline | Follow-up candidate | Result |
|---|---:|---:|---:|---:|---|
| config | 62 | error, 43/62 passed, 0 failed, 0 skipped, 19 refused | 62 | 62 | restored |

A number alone means all selected tests passed. Matching counts cannot establish test identity.
