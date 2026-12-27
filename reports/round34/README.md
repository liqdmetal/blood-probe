# Blood test performance

A = **blood 0.0.23 (#304e45c1, store vintage #ce5d0f30)**, B = **blood 0.0.24 (store vintage #e480e909)** on Linux-x86_64.
Both use the checkout standard library at [f41f089](https://github.com/liqdmetal/blood/tree/f41f0892ae35ed200cbb8bbc991033278bd949d3).

Medians of alternating runs. Positive changes mean more time or memory.
Wall time includes loading, compilation, tests and measurement wrappers.
Peak RSS is GNU time’s maximum resident set size for the command.
These observations are specific to this host and run order. Small differences may be noise.

[Raw samples and compiler hashes](performance.json) · [Method](../../raw/performance.md)

| Package | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| html | 139 | 6 | 2338.6 | 2657.4 | +13.6% | 993.4 | 1012.3 | +1.9% |
| xml | 23 | 6 | 1088.6 | 1244.4 | +14.3% | 716.1 | 781.3 | +9.1% |
| config | 62 | 6 | 2028.5 | 2219.3 | +9.4% | 990.7 | 1010.2 | +2.0% |
| log | 68 | 6 | 2001.7 | 2105.1 | +5.2% | 1074.0 | 1049.4 | -2.3% |
| rational | 21 | 6 | 840.5 | 850.4 | +1.2% | 683.8 | 693.1 | +1.4% |
| toml | 82 | 6 | 5156.6 | 5192.0 | +0.7% | 870.2 | 894.7 | +2.8% |

## Wall time range

Minimum and maximum across all comparable samples, including outliers.

| Package | A ms | B ms |
|---|---:|---:|
| html | 2277.1–2823.4 | 2521.3–3139.9 |
| xml | 987.8–1146.1 | 1094.4–1478.0 |
| config | 1917.0–2122.5 | 2050.7–2282.9 |
| log | 1943.8–2124.3 | 2000.1–17422.1 |
| rational | 814.9–9753.6 | 818.6–860.4 |
| toml | 5084.9–14299.8 | 5030.1–5359.4 |
