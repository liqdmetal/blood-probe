# Blood performance history

Snapshots are grouped by platform, source revision and standard library mode. Snapshots in different groups are never compared. Values are medians of the recorded samples. Changes compare B against A within each row. Host load and CPU allocation can vary between snapshots. Positive change means more time or memory. Incomplete samples are rejected.

## Linux-x86_64 · `f41f0892ae35ed200cbb8bbc991033278bd949d3` · checkout standard library

- **round34** — A: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30); B: blood 0.0.24 (store vintage #e480e909)
- **round37** — A: blood 0.0.23 (#304e45c1, store vintage #ce5d0f30); B: blood 0.0.24 (store vintage #e480e909)

### html

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 139 | 6 | 2338.6 | 2657.4 | +13.6% | 993.4 | 1012.3 | +1.9% |
| round37 | 139 | 4 | 3516.4 | 3952.4 | +12.4% | 894.1 | 872.6 | -2.4% |

### xml

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 23 | 6 | 1088.6 | 1244.4 | +14.3% | 716.1 | 781.3 | +9.1% |
| round37 | 23 | 4 | 1314.8 | 1525.5 | +16.0% | 636.2 | 685.6 | +7.8% |

### config

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 62 | 6 | 2028.5 | 2219.3 | +9.4% | 990.7 | 1010.2 | +2.0% |

### log

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 68 | 6 | 2001.7 | 2105.1 | +5.2% | 1074.0 | 1049.4 | -2.3% |

### rational

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 21 | 6 | 840.5 | 850.4 | +1.2% | 683.8 | 693.1 | +1.4% |

### toml

| Snapshot | Tests | Runs each | A ms | B ms | Change | A MiB | B MiB | Change |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| round34 | 82 | 6 | 5156.6 | 5192.0 | +0.7% | 870.2 | 894.7 | +2.8% |
