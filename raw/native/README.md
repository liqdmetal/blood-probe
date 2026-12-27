# Native Blood workload

A tiny deterministic Blood package for the probe. It checks plain integer
arithmetic that the compiler can lower to native code: a linear step
modulo 2^31, a fold modulo 2^31 - 1, and little-endian byte packing.
All inputs and expected values are literals. The tests use no clock,
randomness, files or network.

## Files

- `workspace.blood` — workspace with the package under `pkg/**`.
- `pkg/nativecheck/package.blood` — package `nativecheck`, no dependencies.
- `pkg/nativecheck/native_tests.blood` — three `test` blocks with `assert`.

## Run

We tested Blood 0.0.23 and 0.0.24 on Linux x86-64.
Check the compiler path first. Running tests executes the code in this
directory, so only run a checkout you trust.

With the Blood binary on `PATH`, from the repository root:

```sh
cd raw/native
blood check pkg/nativecheck
BLOOD_NO_VERDICT_CACHE=1 blood test pkg/nativecheck
```

Expect the summary to include `listed=0 picked=3 executed=3
passed=3 failed=0 skipped=0 refused=0`.

From the repository root, the community runner adds a timeout and a JSON
summary.

```sh
python3 raw/community.py raw/native --blood /path/to/blood --run
```

Without `--run`, the runner refuses and runs nothing.

## Expected results

- `step(0..11)` matches the twelve literal values in the test.
- `fold(n)` for n in 0, 1, 2, 5, 10, 100 and 1000 matches the literals
  computed with Python integers.
- `word32` maps bytes to `b0 | b1<<8 | b2<<16 | b3<<24`.

The expected numbers were computed with these Python functions:

```python
step = lambda x: (x * 1103515245 + 12345) % 2147483648
fold = lambda n: __import__("functools").reduce(
    lambda a, i: (a + step(i)) % 2147483647, range(n), 0)
```
