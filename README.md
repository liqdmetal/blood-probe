# blood-probe

Differential-testing probes, issue reports, and suggested patches for the Blood language
(anomalyco/blood, v0.0.19 pre-alpha, December 2026).

`RESULTS.md` is the report: what was tested, the benchmark numbers, and every upstream finding.
`issues/` holds the exact issue bodies and patch comments posted to anomalyco/blood.
`raw/` holds the harnesses (Python) and patch-application scripts used to reproduce everything.

## Layout

- `RESULTS.md` — report, all rounds (Windows tool differentials, dev build on the lab 3090, jq.test conformance, patches).
- `issues/01..14-*.md` and `*.patch` — upstream issue bodies, comments and diffs as posted.
- `raw/` — differential/fuzz/probe scripts, plus `apply_*.py` scripts that patch a `dev` source tree.
- `raw/run_jqtest_diff.py` needs jq's own `tests/jq.test` (from jq 1.8.2, MIT), not committed here.
- `raw/setup3090_*.sh` — recipe for building `dev` from prebuilt release artifacts (no repo clone on the Windows box).

## Upstream issues filed from this probe

- #2492 bjq Windows LF vs jq CRLF (docs/site Verify nuance)
- #2493 docs filter.blood example needs `ffi: Ffi {}`
- #2495 bjq global regex skips zero-length match after non-empty match — verified fixed on dev 0.1.2; closed upstream
- #2504 bfd Windows `-p` separator mismatch
- #2517 bjq `walk` is eager — patch verified on dev (comment issuecomment-7999775525)
- #2538 bjq datetime arrays shorter than 8 fields rejected — patch verified on dev
- #2539 bjq `strftime("")` fails "unknown system failure" — one-line patch verified on dev
- #427 comment — `@urid`, `_strindices`, `bsearch` type error, 30-byte type-error previews (comment issuecomment-8000123530)
- #427 comment — `todate` via `strftime`, format strings as object keys, `-c`/`--tab`/`--indent` order (comment issuecomment-8000513214)
- #427 comment — `fromjson` single-quoted literal message (comment issuecomment-8000700394); jq.test corpus now 539/550, the 11 remaining blocks are deliberate depth-guard differences
- #2707 btoml `--tagged` exits 2 on invalid TOML; toml-test harness requires decoder exit 1 (parser itself passes 205/474 on 1.0 and 214/467 on 1.1 once wrapped)
- #2708 bmd `--gfm` extended autolinks differ from cmark-gfm: backslash escapes inside candidates, URLs after a literal `<`

All issues and comments are posted on `anomalyco/blood` (which does not accept outside pull requests; suggested patches live in issue comments).
