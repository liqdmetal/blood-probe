# Blood Probe

[![Awesome Blood](https://img.shields.io/badge/Awesome-Blood-7a1f2b)](https://ngmisl.github.io/awesome-blood/)

[Explore the dashboard](https://liqdmetal.github.io/blood-probe/) · [Release checks](https://github.com/liqdmetal/blood-probe/actions/workflows/releases.yml) · [Run locally](raw/dashboard.md)

Compare [Blood](https://github.com/anomalyco/blood) releases, reproduce
regressions and verify fixes against the same workloads.

## Developer toolkit

Start with `python3 raw/probe.py doctor raw/native` to check your compiler
and project manifests. [Try the toolkit](reports/round40/README.md) to
isolate a package regression in Git history or run Blood's native MessagePack
benchmarks. [See the measured results](https://liqdmetal.github.io/blood-probe/#native).

## Replay a real regression in one command

Blood 0.0.24 refused 19 of 62 config tests on an older source checkout.
After a one-line change in CLI derive, all 62 passed on both compilers.
Replay the saved results with Python 3.9+ from the repository root.
No Blood installation or network access is needed.

```sh
python3 raw/triage.py reports/round38/original38/matrix.json --verify-fix reports/round38/patched38/matrix.json
```

[See the draft report](reports/round38/draft.md) · [Verify the fix](reports/round38/verified.md) · [Reproduce the experiment](reports/round38/README.md)

## Package coverage

[Browse all package snapshots](reports/coverage.md) by project, compiler,
source revision and standard library. Regenerate the index from the repository
root with `python3 raw/coverage_index.py --published --out reports/coverage.md`.

**1,150 tests passed across 26 packages** on the
[tested fork revision](https://github.com/liqdmetal/blood/tree/529e10f2d078734694b07af1b0851c4925daae64)
with Blood 0.0.24 on Linux x86-64. This total includes Blood's package tests
and our probes. The browser check runs separately.

[Package results](reports/round32/README.md) · [JSON](reports/round32/results.json) · [Browser example](raw/round30/README.md) · [Suggest a workload](https://github.com/liqdmetal/blood-probe/issues/new?template=workload.md)

## Which Blood release works with this source?

[Run a local release check](reports/round37/README.md) to get a JSON
summary and an exit code for automation. The [performance history](reports/round37/history.md)
shows repeated HTML and XML measurements alongside the original run.

[Compare 0.0.23 and 0.0.24](reports/round33/notes.md) across 26 isolated
packages. Switching standard libraries exposed a CLI ownership issue and
explained why seven rational tests could not run with either bundled library.
The [comparison runner](raw/matrix.py) records compiler hashes and flags
lost passes, unresolved packages and drops in test counts.

The [performance dashboard](reports/round34/README.md) compares wall time
and peak memory on six packages. [Run it locally](raw/performance.md) with
optional limits for either metric.

## Community compatibility

[Community results](reports/round42/README.md) cover selected BloodMotion
geometry, Blood AWS queries, container image references and an offline form exercise with Blood Browser
0.1.5. [Ecosystem watch](https://github.com/liqdmetal/blood-probe/actions/workflows/ecosystem.yml)
tracks public repository and release changes daily. The watch list includes
[Bloodwright](https://github.com/raihankhan-rk/bloodwright) and
[Blood Office](https://github.com/saboorsarem/Blood-Office). Discovery also
checks the `blood-language` GitHub topic. This job collects metadata only.
Candidate projects have not necessarily been compiled or tested.

Run checks and tests for a **trusted local Blood project** with Python 3.9+
and a local compiler. Try the [native arithmetic workload](raw/native/README.md)
from the repository root.

```sh
python3 raw/community.py raw/native --blood /path/to/blood --run
```

Replace `raw/native` with your project directory. The runner requires
`--run` because tests execute project code with your permissions.
Use `--timeout 60` to limit each command to 60 seconds (default 120) and
`--out result.json` to save the JSON printed to stdout. Review the output
before sharing it. Compiler diagnostics can include paths or private data.
[Sample results and exit codes](reports/round36/README.md)

[Blood Browser](reports/round35/notes.md) passed 316 tests across five
isolated packages on both releases. The [source comparison](reports/round35/README.md)
complements the [offline browser exercise](raw/round30/README.md).

## What we check

- **Correctness.** Compare results against independent implementations. The
  [HTML probe](raw/escape_oracle.py) checks text and quoted attributes on 205
  inputs against Python's html.escape, normalizing the apostrophe spelling.
  The 410 comparisons run inside one Blood test.
- **Allocations.** Measure the operation after setup. For example, closing a
  [pool with 128 active keys](https://github.com/anomalyco/blood/issues/8336)
  went from 12 allocations to one in the tested case. Throughput is a separate measurement.
- **Applications.** A [local Blood Browser fixture](raw/round30/browser.py)
  exercises six MCP tools, a form, JavaScript and XML without a model or remote site.

## Reproduce the package report

Use Bash, Python 3.9+, GNU patch and Blood 0.0.24 on Linux. Run from this
repository with a clean checkout of the linked Blood fork, including its std
directory. Review the source first because the suite executes package tests.

```bash
set -eo pipefail
src=../blood
revision=$(git -C "$src" rev-parse HEAD)
bash raw/check-packages.sh "$src" --integrated 2>&1 | tee probe.log
python3 raw/report.py probe.log --revision "$revision" \
    --platform "$(uname -s)-$(uname -m)" --out "run-$revision"
```

Use a new output directory for each run. The report tool rejects incomplete
logs, duplicate package results and skipped or refused tests. Run
`python3 raw/test_report.py` to check the parser. For the older 19-package
patch replay, omit `--integrated` and use upstream revision `33adaff`.

## Earlier work

[Round 30](raw/round30/README.md) adds a local Blood Browser MCP test and expands integrated coverage to 25 packages.
[Round 25](raw/round25/README.md) covers LRU misses and keyed rate limits.
[Round 24](raw/round24/README.md) covers zero-capacity log rings and configuration merges.
[Round 23](raw/round23/README.md) covers equal decimal splits and rational remainders.
[Round 22](raw/round22/README.md) covers quaternion rotations and double-precision vector norms.
[Round 21](raw/round21/README.md) covers inverse timeline lookups and Bézier easing.
[Round 20](raw/round20/README.md) covers histogram bounds and escaped fuzzy queries.
[Round 19](raw/round19/README.md) covers TOML path parsing.
[Round 18](raw/round18/README.md) covers SemVer prerelease comparison.

[Round 17](raw/round17/README.md) covers graph weight updates, short-path
reachability and CSS color name lookup.

[Round 16](raw/round16/README.md) covers Arrow validity masks and Roaring64
intersections, with separate patches and a shared benchmark.

[Round 15](raw/round15/README.md) speeds up ordered quantile batches and
endpoint queries, with shuffled and small batches as controls.

[Round 14](raw/round14/README.md) includes the KLL exact-merge fix, dense
histogram optimization, regression tests and a reproducible Blood benchmark.

## Layout

- `RESULTS.md` — early reports (Windows tool differentials, dev build on the lab 3090, jq.test conformance, patches).
- `issues/01..55-*.md` and `*.patch` — upstream issue bodies, comments and diffs as posted.
- `raw/` — differential/fuzz/probe scripts, plus `apply_*.py` scripts that patch a `dev` source tree.
- `raw/round13/<lane>/` — round 13 library harnesses: Python generators and drivers, plus the small Blood programs they drive (`apps/`). Paths point at the lab machine.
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
- #2708 comment — boundary table (bmd = GFM spec text; cmark-gfm/GitHub link after any punctuation), `www.<single-label>` class, fuzz pass (comment issuecomment-8006514204)
- #2703 comment — confirmed cz-aldabra's `-U -o` patch fixes all 8 fuzz-found cases on dev `12cb7cf5d3` (comment issuecomment-8006513521)
- #2756 bgrep `-S` smart-case differs from rg: literal-free patterns fold, uppercase property names block folding
- #2758 bgrep `-U --json` merges consecutive lines into one match record where rg emits one per line
- #2759 bgrep `-U --vimgrep` emits an extra `:1:1:` row for a zero-length submatch at column 1
- #2760 bmd list stays tight when an item is only an unterminated HTML block opener separated by a blank line — the first patch regressed; use the corrected one (comment issuecomment-8013793631)
- #2969 bawk2 comparing a nonexistent field with a number is inconsistent (static-field literal fast path string-compares; variable/dynamic-index slow path numeric-compares via `Uninit`); POSIX text + busybox awk vs gawk/goawk matrix, root cause and fix direction in `apps/bawk2/vm/format.blood`
- Round 13, libraries: #3352, #3353 (yaml), #3354, #3355, #3356 (bsqlite), #3357 (bgrep), #3359, #3360, #3361 (lua), #3362, #3363, #3364 (grammar), #3365, #3366 (git), #3371 to #3376 (svg), #3377 (sketch), #3378 (graph), #3379 (http). See the table in `RESULTS.md`.
- Patches posted for #2756, #2758, #2759 and the escape part of #2708
- #2707, #2969 and #3378 fixed and closed upstream
- #2493 closed upstream by commit `55228f38` (PR #2723, docs examples fix)

All issues and comments are posted on `anomalyco/blood` (which does not accept outside pull requests).
See [docs/reporting-method.md](docs/reporting-method.md) for the current reporting method (v2: no
patches in issue bodies — their AGENTS.md treats pasted patches as untrusted — bisect regressions,
matrix counts, perf medians/RSS, re-check after fixes) and `python3 raw/issue_status.py` for the
live status of every issue we filed. Outbound targets that do take PRs:
[reports/outbound-2026-12-29.md](reports/outbound-2026-12-29.md).
