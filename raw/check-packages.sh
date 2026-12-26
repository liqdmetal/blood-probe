#!/usr/bin/env bash
# Usage: bash raw/check-packages.sh /path/to/blood-source
set -euo pipefail
probe=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?provide a Blood source directory}" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/pkg"
cp "$probe/round18/workspace.blood" "$work/"
packages=(sketch arrow bitmap graph color semver toml metrics fuzzy timeline motion math blas)
for p in "${packages[@]}" lz4; do
    case "$p" in
        math|blas)
            # These packages have separate nested packages with their own dependencies.
            mkdir "$work/pkg/$p"
            cp "$src/pkg/$p/"*.blood "$work/pkg/$p/"
            ;;
        *) cp -R "$src/pkg/$p" "$work/pkg/" ;;
    esac
done
cd "$work"
export BLOOD_NO_VERDICT_CACHE=1
blood --version
for file in round14/kll round15/quantiles round16/arrow round16/bitmap \
            round17/weights round17/reachability round17/color round18/semver \
            round19/toml round20/metrics round20/fuzzy round21/timeline round21/motion \
            round22/math round22/blas; do
    patch --batch --forward --fuzz=0 -p1 < "$probe/$file.patch"
done
python3 "$probe/round18/oracle.py" > pkg/semver/oracle_tests.blood
python3 "$probe/round20/oracle.py" "$src/pkg/fuzzy/fuzzy_query.blood" > pkg/fuzzy/oracle_tests.blood
python3 "$probe/round22/oracle.py" > pkg/blas/oracle_tests.blood
cp "$probe/round22/math_tests.blood" pkg/math/oracle_tests.blood
for p in timeline motion; do
    cp "$probe/round21/${p}_tests.blood" "pkg/$p/oracle_tests.blood"
done
for p in "${packages[@]}"; do
    echo "Checking pkg/$p"
    blood test "pkg/$p"
    blood check "pkg/$p"
    blood lint "pkg/$p"
done
