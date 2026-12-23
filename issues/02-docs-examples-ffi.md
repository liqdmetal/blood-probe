## Summary

The bundled skill example `share/skill/examples/filter.blood` (repo `skills/blood/examples/filter.blood`)
contains an alternative entry `shout_main` that calls `provide { std.os.Libc } { … }`. Copied into a
fresh `blood new` package it is refused, because the example carries no `package.blood` and nothing
next to it says the manifest needs an FFI declaration. `skills/blood/check-examples` works around this
by giving its scratch snapshot package an explicit FFI declaration ("The snapshot package declares its
abi dependency and FFI explicitly, as the examples use … std.os.Libc"), so the gap only shows up for
someone copying an example into a new project.

(`top3.blood`, which uses `needs { std.os.Libc }` without `provide`, checks cleanly in a fresh package —
only the `provide { std.os.Libc }` form trips this.)

## Environment

- `blood 0.0.19 (#5e13f0cd)`, linux-x86_64 archive (sha256 `1ed9c1a2…`), Ubuntu 24.04 WSL, clang 18.1.3
  (ran with `BLOOD_CPU=generic` to dodge the separate dev-profile TLS link issue)

## Minimal reproduction

```sh
blood new fx
cd fx
cp <archive>/share/skill/examples/filter.blood main.blood
blood check
```

```
[check] rejected service_wiring: cannot provide `std.os.Libc`: package does not declare capability `.Ffi` (filter_demo.shout_main) at main.blood:44:5 (expr 0)
  --> main.blood:44:5
   |
44 |     provide { std.os.Libc } {
45 |         std.os.filter { s, mut o => std.bytes.each_line(s, mut o) { ln, mut out => shout_line(ln, mut out) } }?
...
  hint: declare `ffi: .Some { value: Ffi { symbols: ["..."] } }` in `package.blood` listing any required `@c_fn`, `@export`, or `extern service` symbol names (never `caps: [.Ffi]`; an empty `symbols` list admits none at build time), or wire a pure Blood layer instead
error: 1 definition(s) refused
```

## Expected vs actual

- Expected: the example (or the place that presents it, e.g. SKILL.md or `blood guide ffi`) shows the
  manifest line the example needs.
- Actual: the example file has no manifest and doesn't mention it.

## Workaround (verified)

Add `ffi: Ffi {}` to `package.blood` (`blood guide ffi`: "With no C symbols of your own, `Ffi {}` is
enough for `std.os.Libc`"):

```blood
Package {
    name: "fx"
    ffi: Ffi {}
}
```

`blood check` then passes for `filter.blood`. The other form from the hint
(`ffi: .Some { value: Ffi { symbols: [] } }`) is also accepted.

## Note

The compiler error itself is clear and points at the fix; the issue is only that the bundled
"checked examples" don't say they need a manifest for the `provide` entry, so the first thing a
reader does with them (copy into `blood new`) fails.
