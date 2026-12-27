# Blood ecosystem checks

## Compiler fork

[The fork](https://github.com/liqdmetal/blood/commit/33ccdf857ba85c1cd9b0266b6e4c7141921971c2)
includes upstream through [56a23dd](https://github.com/anomalyco/blood/commit/56a23ddc9e672c5f5c796efa904b05742641b272).
All [26 isolated packages](fork.json) passed 1,153 tests using the checkout
standard library and the released Linux x86-64 Blood 0.0.24 compiler.
This checks the package sources with a released compiler. It does not
rebuild the compiler or test the entire upstream tree. The older integrated
suite includes generated tests and uses different source.

[Six packages](gate41/README.md) passed 396 tests each on 0.0.23 and 0.0.24.
Use the [release check procedure](../round37/README.md) with the revision above.
Omit the package flags to compare all 26. Keep `--checkout-std` enabled.

## Community projects

The [component results](pilots.json) record the exact Git revisions and file lists.
The runner uses Git archives and temporary manifests with empty capabilities.
BloodMotion geometry passed 2 tests. The Blood AWS JMESPath evaluator passed 11.
This covers the selected source files only. It does not render a movie,
contact AWS, load credentials or test either entire application.

Use trusted local clones with the pinned commits available and a trusted
compiler. From the Blood Probe root run

```sh
python3 raw/pilots.py ../bloodmotion ../blood-aws --blood ../blood-0.0.24/blood --run
```

[Blood Browser 0.1.4](https://github.com/context-dot-dev/blood-browser/releases/tag/v0.1.4)
passed the [six-tool loopback exercise](../../raw/round30/README.md).
The Linux x64 compressed asset matched GitHub SHA-256
`69b48fab1370daabe1f35f5a1b32667132eec3e8a3a92b5bd10d35d8531afac1`.
[Recorded result](browser.txt)

## Monitor

[The daily watch](../../.github/workflows/ecosystem.yml) checks default-branch
heads and latest published releases for five repositories against a
[reviewed baseline](ecosystem.json). It also searches the 50 most recently
updated public repositories matching “Blood language” in the description.
Search results are leads. A new candidate may simply have moved into the
window. This feed cannot see Discord or guarantee exhaustive coverage.

```sh
python3 raw/ecosystem.py --baseline reports/round41/ecosystem.json
```

The monitor reads public metadata only. It writes a workflow summary and
a 30-day JSON artifact. It does not run discovered code or automatically
update the dashboard. The separate release workflow runs the two pinned
component checks on its candidate compiler after the package comparison.

## Toolkit additions

- `python3 raw/probe.py doctor raw/native --deep --blood /path/to/blood`
  inspects workspace members and toolchain settings. This is a manifest
  heuristic, so use Blood itself for authoritative parsing.
- [Bisect](../round40/README.md) now reports the preceding revision alongside
  the transition. The real config recovery was confirmed again at `a0b3bda`.
- [Seven extra native workloads](../../raw/bench_extra/README.md) ran under
  Blood 0.0.24 with 15 samples each on Linux x86-64 under WSL, CPU affinity
  0–3. [Raw timings and allocation counters](benchmarks.json)
