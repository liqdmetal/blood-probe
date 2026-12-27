# First ecosystem follow-up

The [monitor](../../.github/workflows/ecosystem.yml) now tracks six projects.
This [baseline](ecosystem.json) records reviewed revisions, so subsequent
changes stay visible until reviewed. The [previous report](../round41/README.md)
describes the package comparison and search limits.

## Compiler ownership tests

At [96a6061d](https://github.com/anomalyco/blood/commit/96a6061d484be7375422f95b600626e37f3bd6ec),
all eight tests in the changed ownership test file passed with Blood 0.0.24
on Linux x86-64. This executes the ownership tests from source using the
released toolchain. It does not bootstrap a new compiler.

```sh
# From a clean upstream checkout at the revision above
BLOOD_JOBS=4 BLOOD_NO_VERDICT_CACHE=1 blood test compiler/own/flow/moved_view_tests.blood
# ok listed=0 picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0
```

## Community checks

[All 16 tests](pilots.json) passed under Blood 0.0.24. Alongside BloodMotion
geometry and Blood AWS queries, the new [distribution source](https://github.com/joe307bad/blood/blob/1bbaa6f7c53b054c1f65882162256351fa332a46/distribution/reference.blood)
checks image names, rejected paths and challenge parsing. The generated manifest
declares no capabilities. The registry client is excluded. No images are pulled.

From the probe root, supply trusted local clones containing the pinned revisions.

```sh
python3 raw/pilots.py ../bloodmotion ../blood-aws --distribution ../container-blood --blood /path/to/blood --run
```

Blood Browser [v0.1.5](https://github.com/context-dot-dev/blood-browser/releases/tag/v0.1.5)
passed the [six-tool offline order form](../../raw/round30/README.md).
The Linux x64 compressed asset matched SHA-256
`5d3ba08d47319c514fd0c03e876e7c497ab8a7a3a1da11097b04530f11faa352`.
[Recorded result](browser.txt)
