## Summary

`btoml --tagged` is documented as the `toml-test` JSON encoding, but when driven by the official
`toml-test` harness every **invalid** fixture fails, because `btoml` exits **2** on parse errors
while the harness requires exit code **1** for rejected input. All 474 invalid 1.0 fixtures are
reported as failures even though `btoml` rejects every one of them.

## Environment

- `dev` HEAD `12cb7cf5d3`, Linux x86_64, v0.0.19 release compiler → `btoml 0.2.0`
- `toml-test v2.2.0` linux-amd64 (embedded test corpus), run with `-toml 1.0` and `-toml 1.1`

## Reproduction

```sh
cat > /tmp/btoml-raw <<'EOF'
#!/bin/sh
exec btoml --tagged
EOF
chmod +x /tmp/btoml-raw
toml-test test -toml 1.0 -decoder /tmp/btoml-raw
```

Every invalid case reports:

```
FAIL invalid/array/double-comma-01
     exit status 2

     want:
       Exit code 1
```

and the run ends with:

```
toml-test v2.2.0 [/tmp/btoml-raw] [no encoder]
  valid tests: 205 passed,  0 failed
encoder tests: no encoder command given
invalid tests:   0 passed, 474 failed
```

`toml-test help test` states the decoder contract: "If the TOML data is invalid, it must exit
with code 1." `btoml`'s documented contract is exit `2` for errors (`apps/btoml/main.blood:10`;
`report_fault` maps `Fault.Parse` → `2` around main.blood:968-982), so the two collide.

## What passes when 2 is mapped to 1

Wrapping the same binary so exit `2` becomes `1` (no other change):

| harness | valid | invalid |
|---|---|---|
| `toml-test -toml 1.0` + `btoml --toml 1.0 --tagged` | 205 / 205 | 474 / 474 |
| `toml-test -toml 1.1` + `btoml --tagged` (default 1.1) | 214 / 214 | 467 / 467 |

So the parser and tagged encoding are fully conformant; only the exit status breaks the harness.
(Default 1.1 mode accepting the 9 TOML-1.0-invalid fixtures — `\xHH` escapes, seconds-optional
times, multi-line inline tables / trailing commas — is expected 1.1 behaviour, not a defect.)

## Suggestion

Under `--tagged`, exit `1` (not `2`) for parse errors — that mode has no other meaning for exit
`1`. Alternatively, document the wrapper in the README's `--tagged` section.
