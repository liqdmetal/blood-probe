# Round 43 — do the filed issues still reproduce on Blood 0.0.25?

Read-only re-check. Source tree `/tmp/blood-src-0.0.25` (v0.0.25 tag), compiler
`/tmp/blood-0.0.25/blood` (sha256 `1b4f8035…`, version `blood 0.0.25 (store
vintage #e480e909)`). Reference binary for bjq: `jq-1.7` on the box (the filed
issues cite jq 1.8.2; noted per row).

The probe repo was not edited except for this note and its table in the round
README.

## 1. Package suites (should stay green)

| Suite | Command | Result |
|---|---|---:|
| pkg/grammar | `blood test pkg/grammar` | 136/136, rc 0 |
| pkg/git | `blood test pkg/git` | 116/116, rc 0 |
| pkg/sketch | `blood test pkg/sketch` | 40/40, rc 0 |
| pkg/graph | `blood test pkg/graph` | 38/38, rc 0 |

330 tests, 0 failures across the four packages the filed patches touch.

## 2. Source re-check of the patch targets

| Issue | Target | 0.0.25 state |
|---|---|---|
| 38 grammar class repeat overlap | `pkg/grammar/ebnf/lower.blood` `has_forks` | `has_forks` is set at **3 sites** (112-113, 247, 259) — the filed patch's one-site gap is not present in the same shape |
| 41 git topo order | `pkg/git/rev.blood` `SortOrder.Topo` | `Topo` documented and present; sort still reads committer time, so the comment-vs-behaviour gap is **unchanged** in shape |
| 49 sketch KLL merge | `pkg/sketch/kll.blood` | merge paths present (`merge_adjacent_tiny16`, `merge_adjacent_med256`); suite 40/40 |
| 50 graph shortest overflow | `pkg/graph/shortest.blood` | `@overflow(wrap)` present at 6 sites plus a shared "overflow tracking, weight validation" section |
| 51 http2 window-before-ack | `pkg/http/h2/recv.blood` | `recv_window` handling present; `settings_ack` not referenced in this file — the filed gap is still consistent with the source |

A grep is not a proof of behaviour; the suite result above is what was actually
run. Where the source still matches the filed description (41, 51), the issue
should be assumed live until its own repro is run.

## 3. bjq — built from the 0.0.25 source, version 0.1.2

Build: `blood build bjq.main --release -o /tmp/bjq-0025` from
`/tmp/blood-src-0.0.25` → `ok: built bjq.main -> /tmp/bjq-0025`, 3,866,992 B.
It reports `bjq 0.1.2`.

| Issue | Case | jq 1.7 here | bjq 0.1.2 (0.0.25) | Verdict |
|---|---|---|---|---:|
| 03 global empty match | `match("a|";"g")`, `a*`, `gsub`, `scan`, `splits` | — | all five match the filed jq 1.8.2 expected values | **fixed** |
| 05 walk eager | object `{"a":1}` | `{"a":5}` rc 0 | `{"a":5}` rc 0 | same as jq — **fixed** |
| 05 walk eager | array `[1]` | error boom rc 5 | error boom rc 5 | same as jq |
| 05 walk eager | scalar `1` | error boom (prints 5) rc 5 | prints 5 then error rc 5 | same shape |
| 06 short datetime arrays | `[2024,2,15] \| strftime` | — | rc 5 `requires parsed datetime inputs` | **still reproduces** |
| 06 short datetime arrays | `[2024,2,15] \| mktime`, `[] \| strftime` | — | rc 5, same message | **still reproduces** |
| 07 empty strftime format | `0 \| strftime("")` | — | rc 5 `strftime/1: unknown system failure` | **still reproduces** |
| 07 empty strftime format | `0 \| strflocaltime("")` | — | rc 5, same | **still reproduces** |

Issue 03's five repros were run verbatim against the 0.0.25 build: `match("a|";
"g")` returns `[[0,"a"],[1,""],[2,""],[3,""]]`, `gsub("a|";"X")` returns
`"XXbXcX"`, `scan` returns `["a","","",""]`, `splits` returns
`["","","b","c",""]` — every one now matches the jq 1.8.2 column in the filed
issue.

## 4. What this means

- **Issue 03 (bjq global empty match) is resolved in 0.0.25.** All five repro
  rows now match jq. The filed issue can be closed or commented as fixed.
- **Issues 06 and 07 still reproduce** on a bjq 0.1.2 built with 0.0.25.
- Issue 05's object case now matches jq; the array and scalar cases behave as
  jq 1.7 does here, so the remaining difference is the jq-1.8.2 vs 1.7
  baseline on this box, not a 0.0.25 regression.
- 4 package suites (330 tests) stay green on 0.0.25.

Not done: the other ~50 issue files (bfd, bgrep, bmd, bawk2, bsqlite, lua,
svg, comment patches) were not re-run.
