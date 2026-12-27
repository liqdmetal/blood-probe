# Extra native Blood microbenchmarks

Standalone `blood bench` workloads for Blood Probe. They need no services,
no network and no extra files. Each workload builds its data from a fixed
LCG seed and checks its result against a constant computed independently in
Python, so a wrong result traps before the timing is reported.

## Run

From the Blood Probe repository root, with a Blood compiler on `PATH`:

```sh
cd raw/bench_extra
blood bench --samples 15 --json .
```

Run one workload:

```sh
blood bench -k fnv .
```

## Workloads

| Function | Work per step | Correctness check |
|---|---|---|
| `bench_fnv1a_64k` | FNV-1a over 64 KiB of fixed bytes | hash equals `0x241735df20c8a993` |
| `bench_histogram_256k` | byte histogram over 256 KiB | FNV checksum of the 256 counts equals `0xaab9833a9eec6895` |
| `bench_sort_4096` | sort 4096 fixed u64 values | first and last values and FNV checksum of the sorted list |
| `bench_binary_search_16k` | 1024 binary searches in 16384 sorted keys | 256 hits and FNV checksum of the hit positions |
| `bench_map_lookup_4096` | 4096 `Map` lookups, half misses | 2048 hits, sum `0x20f36400` and FNV checksum |
| `bench_sieve_100k` | sieve below 100001, count and sum primes | 9592 primes, sum `454396537` |
| `bench_decimal_sum_4096` | split fixed text and parse 4096 u64 values | line count 4096 and sum `310323200` |

The constants come from a separate Python model of the same seed and
arithmetic. `Map` lookups are timed, but building the map is done once before
the loop. `bench_sort_4096` and `bench_histogram_256k` refill a reused `Vec`,
so allocation is included in their timing.
