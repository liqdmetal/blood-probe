# Round 22 — rotations and norms

Tested with Blood 0.0.24 on Linux against upstream
`3933fa0983e784924c031f257abf0c252341f927`. Run
`bash raw/check-packages.sh /path/to/unpatched-blood` from the probe root.
The runner uses the pure Blood packages. It skips the separate math.tex and
blas.cblas packages.

## Quaternion rotation

A half turn around Z should negate X and Y and preserve Z. The doubled
cross product in `Quat.mul_vec3` can overflow even when all three output
coordinates fit in f32. A scaled quarter turn can hit the same problem.

[The patch](math.patch) retains the existing calculation when the result
is finite. On a nonfinite result from finite inputs it evaluates the
rotation matrix with f64 intermediates using the original quaternion and
divides by its squared norm. Zero and invalid quaternions keep their
existing behavior. [Additional tests](math_tests.blood) use signed axis
permutations at four quaternion scales and include invalid inputs.

## Double-precision vector norm

For one unit entry followed by 16 entries of 2^-27, each scaled square is
2^-54. Added separately to 1, each rounds away. Together they change the
rounded norm from 1 to 1.0000000000000004. Scaling all entries by f64.MAX
also exposes an incorrect finite result where the norm should overflow.

[The patch](blas.patch) tracks the rounding residual during summation and
rescales it when the largest magnitude changes. The existing overflow
resolver still handles the final product. [The generator](oracle.py)
checks 45 combinations of scale, tail length and dominant entry position
against 110-digit decimal calculations rounded to binary64. These cases
do not establish correct rounding for every input. The additional arithmetic
has not been benchmarked.

## Reproduce the four original failures

In a disposable upstream checkout with PROBE set to the probe root, apply
only the tests. Run each package separately.

```bash
git apply --include='pkg/math/math_tests.blood' "$PROBE/raw/round22/math.patch"
git apply --include='pkg/blas/blas_tests.blood' "$PROBE/raw/round22/blas.patch"
export BLOOD_NO_VERDICT_CACHE=1
blood test pkg/math
blood test pkg/blas
```
