# Round 19 — TOML path parsing

For a single bare key of at most 16 bytes, `parse_path_with` can return a
one-element vector directly. It uses the package's bare-key validator and
avoids building an intermediate vector of typed segments. The length cap
bounds the extra scan for paths that fall back to the full parser. The typed
API is unchanged.

The regression tests cover both TOML versions, the length boundary, quoted
dots, numeric keys, signed dotted keys, the largest signed index and error
precedence for deeply nested negative indices.

## Measurement

Blood 0.0.24 on Linux, one pinned CPU, 400,000 parses per launch. The
driver warms each executable once, then alternates launch order across
15 pairs. [Samples](timings.txt) report child user plus system CPU seconds,
including startup and result checks. Speedup is baseline median divided by
patched median.

The 7-byte and 16-byte bare keys measured 2.20× and 2.17× respectively.
Other cases ranged from 0.97× to 1.07×. Short compound paths can incur
an extra scan. These measurements do not establish a whole-document gain.

## Reproduce

Set BLOOD_SRC to a Blood checkout containing commit d6681ea4b661cb52d3d67b20bc081cf01a284d91.
Run from this directory with Blood, GNU patch, Python 3 and taskset on PATH.
Choose an available CPU with CPU if CPU 4 is unavailable.

```bash
set -euo pipefail
probe=$PWD
work=$(mktemp -d)
cd "$work"
git -C "$BLOOD_SRC" archive d6681ea4b661cb52d3d67b20bc081cf01a284d91 pkg/toml | tar xf -
cp "$probe/workspace.blood" .
mkdir apps
cp -R "$probe/pathbench" apps/
blood build apps/pathbench -o before19
patch --batch --fuzz=0 -p1 < "$probe/toml.patch"
BLOOD_NO_VERDICT_CACHE=1 blood test pkg/toml
blood build apps/pathbench -o after19
for mode in single short boundary longer dotted quoted index spaced typed; do
    echo "$mode"
    taskset -c "${CPU:-4}" python3 "$probe/measure.py" ./before19 ./after19 "$mode"
done
```
