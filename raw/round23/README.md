# Round 23 — decimal allocation and rational remainder

Run `bash raw/check-packages.sh /path/to/unpatched-blood` from the probe root.
Tests used Blood 0.0.24 on Linux with source revision
`3933fa0983e784924c031f257abf0c252341f927`. The runner uses the checkout's
`std` in an isolated workspace for decimal and rational. The release store
lacks BigInt.is_power_of_two, which rational already calls. Earlier packages
keep their release store because compiling the newer std sources with this
compiler refused four existing color tests in std/cli/internal/derive.blood.

## Decimal

[Decimal.allocate](decimal.patch) checks for equal weights while validating
the total. For equal nonzero weights it divides the rescaled magnitude by
the number of shares once. The first shares receive leftover minor units
in index order. Unequal weights retain the general allocation algorithm.

Splitting -1.25 at scale 2 across 128 weights of 7 took three heap allocations
before the patch and one afterwards. Tests cover negative and zero amounts,
96-bit magnitudes, a carry across the low limb, scale 28, ties and invalid
weight totals.

## Rational

For inline a = n/d and b = m/e where d divides e, [Rational.rem](rational.patch)
computes the unsigned remainder of |n| times (e/d) modulo |m| in 128 bits.
It restores the dividend sign and reduces the remainder over e. The general
path remains available for other denominators and large operands.

Taking i64.MAX modulo 3/4 produced 1/4 with seven heap allocations before
the patch and zero afterwards. Tests include i64.MIN, negative divisors,
zero divisors and normalization.

## Verification

[The test generator](oracle.py) checks seven equal-weight splits with
integer division and 24 signed remainder cases using Python Fraction and
truncation toward zero. Test inputs are constructed before reading the
allocation counters. These are allocation measurements for specific inputs.
Elapsed time and mixed-workload performance were not measured.

To reproduce the original allocation counts, apply only the test hunks to
a disposable checkout, use the matching source standard library, and run
each package. The new allocation assertions should fail.

```bash
git apply --include='pkg/decimal/decimal_tests.blood' "$PROBE/raw/round23/decimal.patch"
git apply --include='pkg/rational/rational_tests.blood' "$PROBE/raw/round23/rational.patch"
export BLOOD_STD_STORE=0 BLOOD_NO_VERDICT_CACHE=1
blood test pkg/decimal
blood test pkg/rational
```
