# Local release checks and performance history

The [six-package check](gate37/README.md) passed 395 tests per compiler
on Blood 0.0.23 and 0.0.24 with the checkout standard library. Its
[JSON summary](gate37/summary.json) records six matching counts and exit 0.

The [bundled library check](bundled37/summary.json) returned exit 1.
Both compilers executed 14 of 21 rational tests and refused seven.
Only fully passing packages contribute to the summary totals, so both
totals are zero here. The same failure on both versions is unresolved.
See [Round 33](../round33/notes.md) for the library requirements.

## Run a release check

Use a trusted checkout, Python 3.9+ and two installed Blood releases.
Tests execute project code. This command runs locally on demand and
requires no download. Keep the compiler installations intact alongside
their bundled libraries. From the probe root, adjust the paths below.

```bash
src=../blood
old=../blood-0.0.23/blood
new=../blood-0.0.24/blood
rev=$(git -C "$src" rev-parse HEAD)
python3 raw/release_check.py "$src" "$old" "$new" --revision "$rev" \
  --out gate37 --summary gate37/summary.json --checkout-std \
  --package html --package xml --package rational --package config \
  --package log --package toml
```

Use source revision `f41f0892ae35ed200cbb8bbc991033278bd949d3` for the
published run. The supplied revision labels your source. Verify it is
clean. Omit package flags for all 26 packages. For the bundled control,
omit `--checkout-std`, select only rational and use a fresh output path.
For [Blood Browser](../round35/notes.md), prepare the isolated source
as described there and pass `--project blood-browser`.

The command prints one JSON object and optionally saves it to a new file.
Use a new directory per run. Exit 0 means the comparison completed with
no lost passes, unresolved packages or drops in passing test counts.
Exit 1 means review the results or a runner error. Exit 2 indicates invalid
arguments or setup. Inspect diagnostics before sharing logs or summaries.

## Compare repeated measurements

The [history](history.md) includes the [original six packages](../round34/README.md)
and [16 new measurements](performance.json) of HTML and XML. The second run
used the same Linux x86-64 machine, compiler hashes and source, with four
runs per compiler per package and CPU affinity 0–5. Round 34 used six runs
and affinity 0–11. Shared host load varied. Compare the compilers within
each run. Changes in absolute times between runs cannot isolate a compiler
effect.

```bash
python3 raw/history.py reports/round34/performance.json \
  reports/round37/performance.json --out history.md
```

Snapshots appear in argument order, grouped by platform, source revision
and standard library mode. The command returns 1 if it excludes any package
for failed, incomplete or inconsistent samples, or cannot write the output.
Invalid snapshot metadata returns 2. Use the [measurement guide](../../raw/performance.md)
to collect another snapshot.
