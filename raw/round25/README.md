# Round 25 — LRU and keyed rate limits

[Fork PR](https://github.com/liqdmetal/blood/pull/1) and tests use Blood
0.0.24 on Linux. The cache, ratelimit and verify sources were identical
on the fork before the patch and upstream df55f9b457865656be479194b87d3beec1793774.

## LRU

[The change](cache.patch) reuses the lookup hash in get_or_insert_with
and skips the second lookup on a miss. A failed loader still counts the
miss and leaves a full cache untouched. Collision tests check promotion,
eviction order and statistics.

[The probe](hash_tests.blood) intentionally allocates once in the test
key's hash function and verifies that calibration first. With a preallocated
LRU, the first miss recorded two calls before and one after. The probe also
checks a hit and a miss that evicts an entry. This measures hash invocations,
not allocations made by normal production keys.

## Keyed limiter

[The change](ratelimit.patch) moves finite-burst rejection before key
lookup in allow, check_n and reserve_n. The test uses a key that fails
if hashed for a request that cannot be admitted. A full key map exercises
the lookup path. Other assertions protect zero-weight and unlimited
requests and confirm that rejecting a different key leaves existing
credit available.

## Reproduction

Run from the probe root with BLOOD_SRC pointing at a clean upstream checkout
of df55f9b. The two original test runs below should each fail one test.
The second pair should pass. No timing claims are made.

```bash
probe=$PWD
work=$(mktemp -d)
cd "$work"
git -C "$BLOOD_SRC" archive df55f9b pkg/cache pkg/ratelimit pkg/verify | tar xf -
cp "$probe/raw/round18/workspace.blood" .
cp "$probe/raw/round25/hash_tests.blood" pkg/cache/
export BLOOD_NO_VERDICT_CACHE=1
for p in cache ratelimit; do
    git apply --include='*_tests.blood' "$probe/raw/round25/$p.patch"
    blood test "pkg/$p"
    git apply --exclude='*_tests.blood' "$probe/raw/round25/$p.patch"
    blood test "pkg/$p"
    blood check "pkg/$p"
    blood lint "pkg/$p"
done
```

For the full suite, use `bash raw/check-packages.sh /path/to/fork --integrated`.
The integrated mode skips patch application and reconstructs the original
fuzzy parser in a temporary file for the differential test. The historical
patch replay targets 33adaff because newer upstream revisions include
independent changes to math, timeline, sketch and bitmap.
