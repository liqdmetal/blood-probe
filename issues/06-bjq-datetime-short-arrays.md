## Summary

`strftime`, `strflocaltime` and `mktime` reject broken-down time arrays shorter than 8 elements
with `requires parsed datetime inputs`. jq 1.8.2 accepts shorter arrays: its `jv2tm()`
(`src/builtin.c`) walks the eight `tm` fields with `jv_array_get()` and `break`s at the first
missing element, leaving the rest zero. This was a jq 1.8.0 change — NEWS.md: "Fix `mktime/0`
overflow and allow fewer elements in date-time representation array" (#3070, #3162). jq 1.7.1 did
reject short arrays.

## Environment

- bjq 0.1.2 built from `dev` HEAD `5fe4578751c9` (blood 0.0.19), Linux x86_64
- jq 1.8.2 linux-amd64 (sha256 `b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f`)

## Reproduction

| filter | jq 1.8.2 | bjq (dev 0.1.2) |
| --- | --- | --- |
| `[2024,2,15] \| strftime("%Y-%m-%dT%H:%M:%SZ")` | `"2024-03-15T00:00:00Z"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[2024,2,15] \| strftime("%j %A")` | `"075 Friday"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[2024,2,15] \| strftime("%s")` | `"1710486000"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[2024,2,15] \| mktime` | `1710460800` | rc 5 `mktime requires parsed datetime inputs` |
| `[2024,2,15,0,0,0] \| mktime` | `1710460800` | rc 5 `mktime requires parsed datetime inputs` |
| `[2024,8,21] \| mktime` | `1726876800` | rc 5 `mktime requires parsed datetime inputs` |
| `[2024,2] \| strftime("%Y-%m-%d")` | `"2024-02-29"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[2024] \| strftime("%Y-%m-%d")` | `"2023-12-31"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[] \| strftime("%Y-%m-%d")` | `"1899-12-31"` | rc 5 `strftime/1 requires parsed datetime inputs` |
| `[] \| mktime` | `-2209075200` | rc 5 `mktime requires parsed datetime inputs` |
| `[2024,2,15] \| strflocaltime("%Y-%m-%dT%H:%M:%SZ")` | `"2024-03-15T00:00:00Z"` | rc 5 `strflocaltime/1 requires parsed datetime inputs` |
| `[2024,2,15] \| todate?` | `"2024-03-15T00:00:00Z"` | (no output) |

Unchanged behaviour that already matches jq: `["x"]` and `[2024,null]` still fail with the same
message; elements past the eighth are ignored; fractional fields in an 8-element array are
truncated (`[2024.5,2,15,0,0,0,0,0] | strftime("%Y-%m-%d")` → `"2024-03-15"` in both).

## Where this lives

- `apps/bjq/jq_stdlib/math_time.blood:379-383` — `civil_of_array` returns `.None` for
  `items.len() < 8`; the doc comment above it ("jq requires eight numeric fields") describes
  jq 1.7.1.
- `apps/bjq/builtins_tests.blood:95` — `test "jq 1.7.1 trusts all eight strftime fields and
  bounds-checks the tables"`; line 96 expects `[1970,0,1,0,0,0] | strftime("%A %j")` to fail and
  line 180 expects `[2020,13,1,0,0,0] | mktime` to fail. jq 1.8.2 returns `"Thursday 001"` and
  `1612137600` for those two.

## Also noticed (same file, smaller)

Out-of-range negative fields are not normalized the way glibc does:
`[2024,-1,15,0,0,0,0,0] | strftime("%Y-%m-%d")` → jq `"2023-12-15"`, bjq `"2024-00-15"`.
(Month 13 already matches: `"2020-14-01"` in both.)
