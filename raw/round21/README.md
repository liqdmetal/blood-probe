# Round 21 — timeline and motion

Tested on Linux with Blood 0.0.24 against upstream
`3933fa0983e784924c031f257abf0c252341f927`. From the probe root, run
`bash raw/check-packages.sh /path/to/unpatched-blood` to replay all packages.

## Timeline

In a unit-speed run of 2^60 frames, `EditClock.when(1)` returned 32768.
On an identity time ramp of the same span, `first_crossing(1.0)` returned
2048. The fixed 44 and 48 halvings left the first tick inside a wide bracket.
[The fix](timeline.patch) stops when the target is hit or the bracket has
no representable interior midpoint. At that boundary it returns the upper
time, which is on the reached side for both directions.

Three regression tests failed before the fix, including a nonlinear case.
[The additional sweep](timeline_tests.blood) checks the first tick of both
APIs for every power-of-two span from 2 through 2^62.

## Motion

A handle at (1e-10, 2e-10) has slope 2. The old endpoint threshold treated
it as absent and reported 1 with a diagonal second handle. For an identity
curve with both end handles collapsed, an input of 1e-36 produced about
3.70e-32. Another identity curve with a first handle at (1e-6, 1e-6)
exited Newton iteration too early at an input of 1e-16.

[The fix](motion.patch) distinguishes zero-length handles from short ones,
uses a relative Newton step tolerance and lets bisection reach a hit or
adjacent floating-point values. Three regression tests failed before the
fix. [The additional checks](motion_tests.blood) cover 630 diagonal curve
samples and 42 cubic inputs whose inverse parameters are known exactly.

These are correctness tests. Extreme inputs may take more iterations.
No runtime speedup is claimed.

## Reproduce the original failures

In a disposable checkout of the revision above with the probe root in PROBE,
apply only the test hunks, then run each package separately.

```bash
git apply --include='pkg/timeline/time_tests.blood' "$PROBE/raw/round21/timeline.patch"
git apply --include='pkg/motion/ease_slope_tests.blood' "$PROBE/raw/round21/motion.patch"
export BLOOD_NO_VERDICT_CACHE=1
blood test pkg/timeline
blood test pkg/motion
```
