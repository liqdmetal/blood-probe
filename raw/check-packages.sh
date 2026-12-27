#!/usr/bin/env bash
# Usage: bash raw/check-packages.sh /path/to/blood-source [--integrated]
set -euo pipefail
case "${2:-}" in
    ""|--integrated) ;;
    *) echo "Expected --integrated or no second argument" >&2; exit 2 ;;
esac
probe=$(cd "$(dirname "$0")" && pwd)
src=$(cd "${1:?provide a Blood source directory}" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/pkg"
cp "$probe/round18/workspace.blood" "$work/"
packages=(sketch arrow bitmap graph color semver toml metrics fuzzy timeline motion math blas decimal rational log config cache ratelimit)
if [[ ${2:-} == --integrated ]]; then
    packages+=(noise pool trie cbor msgpack xml html)
fi
for p in "${packages[@]}" lz4 verify; do
    case "$p" in
        math|blas)
            # These packages have separate nested packages with their own dependencies.
            mkdir "$work/pkg/$p"
            cp "$src/pkg/$p/"*.blood "$work/pkg/$p/"
            ;;
        log)
            mkdir "$work/pkg/log"
            cp -R "$src/pkg/log/internal" "$src/pkg/log/"*.blood "$work/pkg/log/"
            ;;
        *) cp -R "$src/pkg/$p" "$work/pkg/" ;;
    esac
done
cd "$work"
export BLOOD_NO_VERDICT_CACHE=1
blood --version
echo "Probe plan: ${packages[*]}"
# The release compiler reports existing sleep_in_test warnings in log.
# Compare the complete diagnostics and exit status before and after patching.
log_lint() {
    local status=0
    blood lint pkg/log > "$1" 2>&1 || status=$?
    if (( status != 0 )) && { (( status != 1 )) || ! grep -q 'lint\[sleep_in_test\]' "$1"; }; then
        cat "$1" >&2
        return 1
    fi
    echo "$status" >> "$1"
}
log_lint log.before
for file in round14/kll round15/quantiles round16/arrow round16/bitmap \
            round17/weights round17/reachability round17/color round18/semver \
            round19/toml round20/metrics round20/fuzzy round21/timeline round21/motion \
            round22/math round22/blas round23/decimal round23/rational \
            round24/log round24/config round25/cache round25/ratelimit; do
    if [[ ${2:-} == --integrated ]]; then break; fi
    if [[ $file == round17/weights ]] && patch --dry-run --force --reverse --fuzz=0 -p1 < "$probe/$file.patch" >/dev/null; then
        echo "Graph weight patch already present"
        continue
    fi
    patch --batch --forward --fuzz=0 -p1 < "$probe/$file.patch"
done
python3 "$probe/round18/oracle.py" > pkg/semver/oracle_tests.blood
if [[ ${2:-} == --integrated ]]; then
    python3 "$probe/escape_oracle.py" > pkg/html/oracle_tests.blood
    cp pkg/fuzzy/fuzzy_query.blood fuzzy_original.blood
    patch --force --reverse --fuzz=0 fuzzy_original.blood < <(sed '/^--- a\/pkg\/fuzzy\/fuzzy_tests.blood/,$d' "$probe/round20/fuzzy.patch")
    python3 "$probe/round20/oracle.py" fuzzy_original.blood > pkg/fuzzy/oracle_tests.blood
else
    python3 "$probe/round20/oracle.py" "$src/pkg/fuzzy/fuzzy_query.blood" > pkg/fuzzy/oracle_tests.blood
fi
cp "$probe/round25/hash_tests.blood" pkg/cache/hash_tests.blood
python3 "$probe/round22/oracle.py" > pkg/blas/oracle_tests.blood
cp "$probe/round22/math_tests.blood" pkg/math/oracle_tests.blood
for p in decimal rational; do
    python3 "$probe/round23/oracle.py" "$p" > "pkg/$p/oracle_tests.blood"
done
for p in timeline motion; do
    cp "$probe/round21/${p}_tests.blood" "pkg/$p/oracle_tests.blood"
done
for p in "${packages[@]}"; do
    echo "Checking pkg/$p"
    (
        # These tests need the checkout's BigInt implementation. Keep the
        # earlier packages on the release store used for their baselines.
        if [[ $p == rational || $p == decimal ]]; then
            if [[ ! -d numeric ]]; then
                mkdir -p numeric/pkg
                cp -R "$src/std" numeric/
                cp -R pkg/decimal pkg/rational numeric/pkg/
                echo 'Workspace { members: ["std", "pkg/**"] }' > numeric/workspace.blood
            fi
            cd numeric
            export BLOOD_STD_STORE=0
        fi
        blood test "pkg/$p"
        blood check "pkg/$p"
        if [[ $p == log ]]; then
            log_lint log.after
            diff -u log.before log.after
            echo "Log lint unchanged from baseline"
        else
            blood lint "pkg/$p"
        fi
    )
done
echo "Probe complete"
