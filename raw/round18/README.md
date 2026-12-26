# SemVer prerelease comparison

[semver.patch](semver.patch) compares shared prerelease prefixes eight bytes
at a time. The scalar comparator resumes with enough context to distinguish
numeric and alphanumeric identifiers. Removing the same number of shared
leading digits preserves numeric length ordering. A separate shortcut
handles short tags ending in a single digit after an identical dotted prefix.
Build metadata still has no effect on precedence.

## Evidence

Blood 0.0.24, Linux x86-64, packages from anomalyco/blood dev
9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67. The original 13 tests passed.
The patch adds boundary tests. [oracle.py](oracle.py) generates an additional
test using Python tuple ordering, arbitrary-precision integers for numeric
identifiers and ASCII ordering for the others. All 1,833,316 ordered pairs
of 1,354 generated tags agreed. This covers the generated corpus only.

The [combined runner](../check-packages.sh) applied all eight patches with
zero fuzz and passed 206 tests with caching disabled. Counts were sketch 45,
Arrow 42, bitmap 27, graph 39, color 38 and SemVer 15 including the oracle.
Check and lint exited successfully. Other packages retain advisory lints.

## Performance

[Raw timings](timings.txt) cover three million comparisons of two parsed
versions per process. Each case uses one warmup and seven alternating pairs
on one pinned CPU, including startup. The pairs are repeated synthetic inputs,
so these timings do not predict the speed of a package resolver or sort.

| Pair | Original ms | Patched ms |
| --- | ---: | ---: |
| Equal nightly tags, different build metadata | 133.70 | 28.42 |
| rc.1 vs rc.2 | 26.93 | 19.07 |
| Different initial letters | 6.19 | 5.48 |
| Final nightly number differs | 139.82 | 34.86 |
| Nightly date differs | 125.99 | 50.71 |
| 41-digit numeric tags | 103.88 | 87.30 |

## Reproduce

In a new directory with PROBE pointing to this directory and BLOOD_SRC
pointing to the upstream repository, run the following with an available CPU.

```sh
set -eu
git -C "$BLOOD_SRC" archive 9a3e9a332fc6c3751ffc822dba5e6b77d7c20d67 pkg/semver | tar xf -
cp "$PROBE/workspace.blood" .
mkdir apps
cp -R "$PROBE/verbench" apps/
blood test pkg/semver
blood build apps/verbench -o ./before18
patch --fuzz=0 -p1 < "$PROBE/semver.patch"
blood build apps/verbench -o ./after18
python3 "$PROBE/oracle.py" > pkg/semver/oracle_tests.blood
BLOOD_NO_VERDICT_CACHE=1 blood test pkg/semver
blood check pkg/semver
blood lint pkg/semver
for mode in equal short early late middle numeric; do
    taskset -c 4 python3 "$PROBE/measure.py" ./before18 ./after18 "$mode"
done
```
