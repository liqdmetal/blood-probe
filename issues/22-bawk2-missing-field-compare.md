### Summary

Comparing a nonexistent field (`$k`, `k > NF`) with a number gives different answers depending on how the field index and the number are written.

Single empty input line (`printf '\n'`):

```
bawk2 'BEGIN { x = 0 } { print ($2 == 0), ($2 == x), ($(1+1) == 0), (NF > $1), ($2 == $1), ($2 == "") }'
```

| awk | `$2 == 0` | `$2 == x` (x=0) | `$(1+1) == 0` | `NF > $1` | `$2 == $1` | `$2 == ""` |
|---|---|---|---|---|---|---|
| gawk 5.3.0 | 0 | 0 | 0 | 1 | 1 | 1 |
| goawk 1.34.0 | 0 | 0 | 0 | 1 | 1 | 1 |
| busybox awk 1.35.0 | 1 | 1 | 1 | 0 | 1 | 1 |
| **bawk2 0.2.0 (dev 860c00a5)** | **0** | **1** | **1** | **0** | 1 | 1 |

`$2 == 0` and `$2 == x` with `x = 0` compare the same missing field with the same value and disagree.

Second form, input `"a b\n"`:

```
bawk2 'BEGIN { y = 0 } { print ($3 == 0), ($(1+2) == 0), ($3 == y) }'
```

| awk | `$3 == 0` | `$(1+2) == 0` | `$3 == y` |
|---|---|---|---|
| gawk 5.3.0 | 0 | 0 | 0 |
| goawk 1.34.0 | 0 | 0 | 0 |
| busybox awk 1.35.0 | 1 | 1 | 1 |
| **bawk2 0.2.0** | **0** | **1** | **1** |

(`$2 == 0.0`, `$2 == 1-1`, `$2 == 0+0` and `$2 == 0*1` all give 0 like `$2 == 0`; only the runtime numeric operands — a variable, `NF`, `length($0)`, `int(...)` — and any dynamic field index flip to the numeric result.)

### Where the two paths split

- **Static field vs numeric literal/immediate** — `vm_exec_cmp_field_num` (`apps/bawk2/vm/format.blood:169`). When the index is past `NF`:

  ```blood
  let fidx: u64 = (k - 1u32).to_u64()
  if fidx >= vm.rec.fields.len() {
      return vm_cmp_field_bytes_vs_num(rel, fb, "", false, mut vm.scratch_a, vm.convfmt.view_of(), vm.enc)
  }
  ```

  `can_strnum = false`, so `vm_cmp_field_bytes_vs_num` falls through to `eval_rel_bytes(rel, "", "0")` — a string comparison → 0.

- **Variable / expression / dynamic index** — `vm_pin_cmp_vreg` (`apps/bawk2/vm/eval.blood:440`) maps a past-NF `RecSpan` to `Val.uninit()`, and `eval_rel_vals_scratch` (`apps/bawk2/value.blood:775`) starts with `if !a.is_str() && !b.is_str() { return eval_float_rel(op, a.as_f64(), b.as_f64()) }` — `Uninit` vs a number is a numeric comparison → 0 == 0 → 1.

### Which side is "right"

POSIX (XCU awk, POSIX.1-2024): "References to nonexistent fields (that is, fields after `$NF`), shall evaluate to the uninitialized value", and comparisons "shall be made numerically: if both operands are numeric, if one is numeric and the other has a string value that is a numeric string, if both have string values that are numeric strings, or if one is numeric and the other has the uninitialized value. Otherwise, operands shall be converted to strings ... and a string comparison shall be made".

So the numeric result (the slow path, busybox awk) matches the POSIX text; gawk and goawk treat a missing field as the empty string. Either semantic is defensible, but one tree returning `0` for `$2 == 0` and `1` for `$2 == x` cannot be.

The test suite currently asserts both:

- `vm_tests.blood:1296`: `"{ print ($2 == $1), ($2 == \"\") }"` on `"0\n"` asserts `"1 1\n"` — the `Uninit`/numeric path,
- the robustness block (`vm_tests.blood:1930`): `"$5 == 0 { c++ } END { print (c == \"\") }"` on `"a b\nc d\n"` asserts no hit — the empty-string fast path.

### Suggested direction

Stay with the `Uninit`/numeric semantic (as `vm_tests.blood:1296` already does, and as the POSIX text reads) and make the fast path agree: in `vm_exec_cmp_field_num`, when `fidx >= vm.rec.fields.len()`, compare as `Uninit` vs the number (e.g. delegate to `eval_rel_vals_scratch(rel, Val.uninit(), Val.float(fb), ...)` / `eval_float_rel(rel, 0.0, fb)`) instead of `vm_cmp_field_bytes_vs_num(..., "", false, ...)`.

If gawk/goawk parity (missing field is the empty string) is preferred instead, `vm_pin_cmp_vreg` should pin a past-NF field as the empty `Str` rather than `Val.uninit()` and `vm_tests.blood:1296` updated to match.

### Notes

- Found by randomized differential fuzzing of POSIX awk programs (6 seeds x 500 programs; bawk2 0.2.0 dev 860c00a5 vs gawk 5.3.0 default, goawk 1.34.0, busybox awk 1.35.0). 12 programs diverged from all three references; every one involved a nonexistent-field comparison. No other divergence class in 3,000 programs.
- Not claimed as a bug: `length(arr)` on an array returns a value in bawk2 where gawk exits with `fatal: length: received array argument` — POSIX leaves this unspecified.
- bawk2 sources are unchanged between dev `860c00a5` (the build tested) and dev `7a91469b22`.
