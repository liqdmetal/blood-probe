# Comparing Blood 0.0.23 and 0.0.24

The [26-package comparison](README.md) holds the fork source fixed at
[529e10f](https://github.com/liqdmetal/blood/tree/529e10f2d078734694b07af1b0851c4925daae64).
We verified the Linux x86-64 release archives against GitHub's asset digests.
These are package tests only, without the generated comparison cases from
[the integrated suite](../round32/README.md). Test counts from the two modes
are not directly comparable.

## What changed

- **config** could not load with the bundled 0.0.23 library because
  `std.meta.check_target_non_generic` was missing. All 62 tests passed on 0.0.24.
- **log** ran 67 tests on 0.0.23 and refused one that needed
  `SpanContext.parse_traceparent`. All 68 passed on 0.0.24.
- **rational** ran 14 tests and refused seven on both releases. The package
  calls `BigInt.is_power_of_two`, missing from both bundled libraries.

## Why the standard library matters

[Repeating those three packages with the checkout library](control33/README.md)
made rational and log pass on both releases. The 0.0.24 compiler then refused
19 config tests because CLI derive moved a refinement from a borrowed parameter.
Reversing compiler order reproduced the result.

Upstream [already fixed it](https://github.com/anomalyco/blood/commit/22b0799a9069d351df788755938c36edd617d624).
After [porting just the clone](https://github.com/liqdmetal/blood/commit/a0b3bda3032c510e133a27a6636dea9967db1e28),
[all 151 tests passed on both compilers](confirm33/README.md) with the checkout
library. The bundled library results above still apply to their original setup.

## Run the comparison

Use Python 3.9+ on Linux, two unpacked Blood releases with their bundled
standard libraries, and a clean trusted Blood source checkout. This runs
native code. Use a separate environment for untrusted projects. From the
Blood Probe root, set the paths to match your machine.

```bash
src=../blood
old=../blood-0.0.23/blood
new=../blood-0.0.24/blood
rev=$(git -C "$src" rev-parse HEAD)
python3 raw/matrix.py "$src" "$old" "$new" --revision "$rev" --out bundled
python3 raw/matrix.py "$src" "$old" "$new" --revision "$rev" --out checkout \
  --checkout-std --package rational --package config --package log
```

Use the original revision above to reproduce both nonzero runs, then the patched
revision for the second command with a fresh output directory. Each package
gets a temporary workspace containing only that package and required peers.
Each run writes Markdown, JSON and local logs. Review logs before sharing them.
The supplied revision labels the source. The runner does not verify a clean
checkout or fetch code. A package timeout defaults to 180 seconds.

Exit 1 means the candidate has a non-passing package or ran fewer passing tests
in a package that passed on both releases. The runner finishes the rest of the
matrix before returning this status. A missing report means the run did not
complete. Equal test counts alone cannot establish identical behavior.
