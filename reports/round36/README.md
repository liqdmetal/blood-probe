# Community runner smoke tests

Both local projects passed `blood check` and all three of their tests with
each compiler on Linux x86-64. These are functional checks. The recorded
durations include compiler startup and can vary with caches and host load.

| Project | 0.0.23 | 0.0.24 |
|---|---|---|
| [Native arithmetic](../../raw/native/README.md) | [3/3](native-compiler23.json) | [3/3](native-bin.json) |
| Blood Browser base package | [3/3](pilot36-compiler23.json) | [3/3](pilot36-bin.json) |

For the [negative control](negative36.json), we changed only the expected
packed word in a temporary copy from 67305985 to 67305986. Blood 0.0.24
reported two passes and one failed assertion. The runner exited 1.

## Reproduce

Use trusted local source and compilers. The runner launches commands in
the project directory and inherits your environment. It provides no sandbox.
From the probe root, adjust paths and run with each compiler.

```bash
set -eo pipefail
compiler=../blood-0.0.24/blood
python3 raw/community.py raw/native --blood "$compiler" --run

# Isolate the dependency-free base package from the Browser workspace.
project=$(mktemp -d)
git -C ../blood-browser archive 7de0bf2d81da4c5505af7010505c4ca4ab850599 pkg/base | tar -x -C "$project"
cp raw/native/workspace.blood "$project/"
python3 raw/community.py "$project" --blood "$compiler" --run
```

## Exit codes

- **0** means the compiler version command, check and test succeeded.
  The runner requires one complete Blood test summary with a positive
  count and matching picked, executed and passed totals. Failed, skipped
  and refused counts must all be zero. Verdict caching is disabled.
- **1** indicates a command failure, timeout, invalid test summary or
  failure to write the requested output file. After a failed check the
  runner still attempts tests to collect diagnostics.
- **2** indicates invalid setup or missing opt-in. Without `--run` the
  compiler is never launched.

The runner records up to five trailing nonblank lines per command,
limited to 1,000 characters. Review them before publishing results.
