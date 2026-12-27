# Compare Blood test time and memory

Use Linux, Python 3.9+, GNU time at `/usr/bin/time`, GNU timeout and two
unpacked Blood releases. Use trusted source and compiler builds. Running
package tests executes code. From the Blood Probe root, set these paths
to your local copies.

```bash
src=../blood
old=../blood-0.0.23/blood
new=../blood-0.0.24/blood
rev=$(git -C "$src" rev-parse HEAD)
python3 raw/performance.py "$src" "$old" "$new" --revision "$rev" \
  --out snapshot --runs 6 --package html --package xml --package config \
  --package log --package rational --package toml
```

Omit the package flags to run all 26. Use a new output directory each time.
The supplied revision labels the source, so verify the checkout is clean.
The [published snapshot](../reports/round34/README.md) used a Ryzen 7 9800X3D
with CPU affinity 0–11 on Linux x86-64. Its source was the selected packages,
dependencies and standard library from fork revision
`f41f0892ae35ed200cbb8bbc991033278bd949d3`.

## How to read the results

- Each sample starts in a fresh workspace with the same checkout standard
  library and verdict caching disabled. Both compilers run once per pair.
  The baseline goes first in pair one, the candidate in pair two, and so on.
  Six pairs give each compiler three first turns. No warmup is discarded.
- The monotonic clock starts after staging and stops when the command exits.
  This includes process startup, GNU timeout and time, compilation and tests.
  It cannot isolate generated code performance. OS caches and host load can
  affect the results. Repeat on an idle host before attributing a change.
- GNU time reports peak resident memory in KiB. Each column shows the median
  of the individual peaks converted to MiB. It does not sum concurrent memory
  across a process tree. Changes use the unrounded medians.
- A timeout (180 seconds by default), missing or invalid test summary,
  failure, refusal, skip or different pass count suppresses the comparison
  for that package and causes exit 1. Equal counts alone cannot prove test
  identity. Use at least three runs per compiler.
- To gate a local run, append e.g. `--max-wall-increase 20 --max-rss-increase 10`.
  Either median exceeding its limit prints `review` and causes exit 1 after
  the run. Limits are optional whole percentages. Equality passes.
- Publish only the completed `performance.json` and `README.md` together in
  a directory under `reports/`. Keep `logs/` local. They can contain local
  paths and diagnostic details.

The repository CI runs Python harness tests on Windows x64, Linux x64 and
Linux ARM64. Those checks validate the report logic and published fixtures.
Only the platform named on a performance report ran that Blood benchmark.
