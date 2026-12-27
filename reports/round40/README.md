# Blood Probe developer toolkit

From the Blood Probe root, use Python 3.9+ and Git. Doctor needs only an
installed Blood compiler. Bisect and Bench need a trusted local copy of
[the Blood fork](https://github.com/liqdmetal/blood) with the relevant Git
history. The examples use Linux or WSL and Blood 0.0.24. Adjust the paths.

## Doctor

```sh
python3 raw/probe.py doctor raw/native --blood ../blood-0.0.24/blood
python3 raw/probe.py doctor ../blood-browser --blood ../blood-0.0.24/blood --json
```

Doctor checks for a workspace or package manifest, a readable declaration,
and an executable compiler. It runs only the selected compiler's
`--version` in a temporary directory. It checks a literal workspace
toolchain version when present. Exit 1 means it found a setup issue.
This is a quick text check. Use `python3 raw/probe.py check PROJECT --run`
to actually compile and execute tests.

The native fixture passed. Blood Browser at `7de0bf2` requests 0.0.21,
so Doctor flagged our 0.0.24 compiler. A version mismatch alone does not
establish incompatibility.

## Bisect

[See all five probes](recovery.json) across seven first-parent revisions.
Blood 0.0.24 refused 19 of 62 config tests at `529e10f`. The next revision,
[the CLI refinement fix](https://github.com/liqdmetal/blood/commit/a0b3bda3032c510e133a27a6636dea9967db1e28),
passed all 62. This independently located the [previously verified fix](../round38/README.md).

```sh
python3 raw/probe.py bisect ../blood 883c9bd a0b3bda \
  --package config --tests 62 --checkout-std --recovery \
  --blood ../blood-0.0.24/blood --run
```

Omit `--recovery` to locate the first failing revision after a passing
one. Use a single transition on the first-parent chain. A merge can be
the boundary. Narrow the range if the result changed more than once or
tests are flaky. Supply the expected selected count with `--tests`.
Matching counts do not guarantee identical tests.

The command verifies both endpoints, then tests midpoint revisions. It
uses Git archives and temporary workspaces, leaving the working checkout
and index alone. Only full passes and summaries with failures or refusals
classify a revision. A changed count, load error, timeout, missing package
or ambiguous summary stops the search. Exit 0 identifies a boundary.
Inspect the JSON probe list before attributing a cause.

## Native benchmarks

[Raw measurements](msgpack.json) · [Dashboard](https://liqdmetal.github.io/blood-probe/#native)

```sh
python3 raw/probe.py bench ../blood f41f089 --blood ../blood-0.0.24/blood --run
```

The first benchmark suite runs the fork's seven existing
[MessagePack workloads](https://github.com/liqdmetal/blood/blob/f41f0892ae35ed200cbb8bbc991033278bd949d3/pkg/msgpack/bench_tests.blood).
All 61 package tests passed before measurement. Blood's native bench
harness ran with 100 ms warmup and 100 ms minimum timing, 15 samples per
workload and CPU affinity 0–3 on Linux x86-64 under WSL. Use `--samples N`
for a different sample count, at least five. JSON includes timings, raw
batches, checksums and allocation counts. Each workload does different
work. Compare the same workload across runs in equivalent environments.

Bisect and Bench require explicit `--run` because they execute code from
Git history with your permissions. They do not download compilers or source.
For release comparisons and report drafts, use `python3 raw/probe.py releases --help`
and `python3 raw/probe.py triage --help`.
