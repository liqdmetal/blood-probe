## Summary

An empty format string makes `strftime` and `strflocaltime` fail:

```sh
$ bjq-dev -nc '0 | strftime("")'
jq: error (at <stdin>:0): strftime/1: unknown system failure     # rc 5

$ jq -nc '0 | strftime("")'
""                                                                # rc 0
```

jq only treats a zero-length `strftime()` result as a failure when the format string is non-empty:

```c
int fmt_not_empty = *fmt != '\0';
...
if ((n == 0 && fmt_not_empty) || n > max_size) {
  ... return jv_invalid_with_msg(jv_string("strftime/1: unknown system failure"));
}
```

`time_apply` in `apps/bjq/jq_stdlib/math_time.blood:604-606` (inside `time_apply`, line 585) checks only `text.len() == 0`:

```
    let text = format_civil(c, fmt[..end])
    if text.len() == 0 { fail runtime("${name}/1: unknown system failure") }
    .Str(move text)
```

so a legitimately empty result is reported as a failure.

## Environment

- bjq 0.1.2 built from `dev` HEAD `5fe4578751c9` (blood 0.0.19), Linux x86_64
- jq 1.8.2 linux-amd64 (sha256 `b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f`)

## Reproduction

| filter | jq 1.8.2 | bjq (dev 0.1.2) |
| --- | --- | --- |
| `0 \| strftime("")` | `""` | rc 5 `strftime/1: unknown system failure` |
| `0 \| strflocaltime("")` | `""` | rc 5 `strflocaltime/1: unknown system failure` |
| `0 \| gmtime \| strftime("")` | `""` | rc 5 `strftime/1: unknown system failure` |
| `[2024,2,15,0,0,0,0,0] \| strftime("")` | `""` | rc 5 `strftime/1: unknown system failure` |
| `0 \| strftime("" \| ., @uri)` | `""` then `""` | rc 5, no output |

Non-empty formats are unaffected (including `"%"` and `"%Q"`, which both tools return unchanged).
This showed up as a failure of the `strflocaltime("" | ., @uri)` case in jq 1.8.2's own
`tests/jq.test`.
