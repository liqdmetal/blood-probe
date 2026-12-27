# Nineteen config tests refused, then restored

Blood 0.0.23 passed all 62 config tests on the [original source](https://github.com/liqdmetal/blood/tree/529e10f2d078734694b07af1b0851c4925daae64).
Blood 0.0.24 passed 43 and refused 19 before they ran. CLI derive moved a
refinement from a borrowed parameter. Upstream had [already fixed this](https://github.com/anomalyco/blood/commit/22b0799a9069d351df788755938c36edd617d624).
We repeated the run with [the one-line clone change](https://github.com/liqdmetal/blood/commit/a0b3bda3032c510e133a27a6636dea9967db1e28).
Both compilers passed all 62. The source changed between runs. We held the
compiler binaries, Linux x86-64 host and checkout library mode constant.

[Original JSON](original38/matrix.json) · [Follow-up JSON](patched38/matrix.json) · [Draft](draft.md) · [Verification](verified.md)

## Replay the saved reports

Run from the Blood Probe root with Python 3.9+. The first command exits
1 because it found a lost pass. The second exits 0 because the follow-up
restored the count. Neither command executes project code or posts issues.

```sh
python3 raw/triage.py reports/round38/original38/matrix.json
python3 raw/triage.py reports/round38/original38/matrix.json --verify-fix reports/round38/patched38/matrix.json
```

Draft mode takes one or more matrix files. It flags a previously passing
package that stops passing or runs fewer tests. Failures on both versions
are handled by the [release check](../round37/README.md). Use `--out draft.md`
to save Markdown. Review the metadata and confirm the cause before sharing.

Verification checks compiler hashes in order, project, platform, standard
library mode, local XML revision and package selection. Both follow-up
compilers must pass at least the highest previous fully passing count for
each package. The follow-up candidate must also keep up with the follow-up
baseline. Exit 1 means a package needs review. Exit 2 indicates an input
or output error. Counts cannot prove test identity or establish causality.

## Run the compilers

Use trusted local copies of the Blood fork and two installed compiler
releases. Tests execute native code. Adjust paths and use fresh output
directories. The first invocation should exit 1 and the second 0.

```bash
set -o pipefail
run_config() {
  local src
  src=$(mktemp -d) || return 2
  git -C ../blood archive "$1" std pkg/config pkg/toml | tar -x -C "$src" || return 2
  python3 raw/matrix.py "$src" ../blood-0.0.23/blood ../blood-0.0.24/blood \
    --revision "$1" --package config --checkout-std --out "$2"
}
run_config 529e10f2d078734694b07af1b0851c4925daae64 original
run_config a0b3bda3032c510e133a27a6636dea9967db1e28 patched
python3 raw/triage.py original/matrix.json --verify-fix patched/matrix.json
```

## Check the native fixture independently

`python3 raw/native_oracle.py` recalculates 22 expected values in the
[native workload](../../raw/native/README.md) using Python integers and
little-endian byte conversion. It checks the fixture's literal values
without invoking Blood. Pass a file path to check a modified copy.
Run the native tests separately to exercise the compiler.
