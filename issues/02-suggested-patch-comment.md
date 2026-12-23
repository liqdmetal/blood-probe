Since outside PRs aren't accepted, here is the small docs change I'd suggest in case it's useful.

`skills/blood/SKILL.md` line 216 (dev):

```diff
-| A whole program | `examples/` |
+| A whole program | `examples/` (an example that calls `provide { std.os.Libc }` needs `ffi: Ffi {}` in `package.blood` when copied into a new package) |
```

And a one-line addition to the `///` header of `skills/blood/examples/filter.blood`:

```
/// `shout_main` uses `provide { std.os.Libc }`: a fresh package needs `ffi: Ffi {}` in `package.blood`.
```

Verified on 0.0.19 linux-x86_64: adding `ffi: Ffi {}` to `package.blood` makes `blood check` pass for `filter.blood`, and `blood guide ffi` already documents the `Ffi {}` minimal form ("With no C symbols of your own, `Ffi {}` is enough for `std.os.Libc`").
