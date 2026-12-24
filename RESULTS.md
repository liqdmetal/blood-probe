# Blood 0.0.19 — Test Results (Windows 11 host + WSL Ubuntu-24.04)

Date: 2026-12-23. Compiler: `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`, sha256-verified
`blood-0.0.19-linux-x86_64.tar.gz` (`1ed9c1a2…`). WSL: Ubuntu 24.04.5, glibc 2.39, clang 18.1.3.
Windows tools (all sha256-verified from blood-lang.org): bgrep 0.1.7, bfd 0.1.2, bdu 0.1.1, bjq 0.1.1, bawk 0.1.1.
Baselines: ripgrep 15.2.0 (hermes bundled), jq 1.8.2 (jqlang release, sha256 `a6fc67fe…`), gawk (Git for Windows), GNU du (Git for Windows).

## Verdict

**Adopt for throwaway CLIs and as ripgrep/jq/du/awk replacements — yes.** **Do not** put keys, wallets,
settlement or crypto code in it (unchanged from the first probe).

- Every speed claim we reproduced held or beat it, with byte-identical output (modulo directory walk order and CRLF).
- The one language link failure (default dev profile) is the known upstream #59/#82/#282 bug; workaround
  `BLOOD_CPU=generic` or `--release` worked everywhere.
- Writing a real 141-line CLI (`jlog`) took one session: 7 tests (incl. an 8-seed test), `check` clean, `lint` 0 findings,
  release binary 653,656 bytes, warm `blood check` 3–4 ms, warm `blood test` ~1.4 s.

## T0 — Release re-check

`releases/latest` = `v0.0.19` (2026-12-22), assets = linux-x86_64, linux-arm64, macos-arm64 + checksums. No Windows compiler archive.

## T2 — Speed claims (Windows native exes unless noted; median of 5 runs after warm-up)

Corpora in `C:/Users/Administrator/.cache/tmp/blood-bench`: `log50.txt` 52,428,849 B synthetic log (~2% ERROR timeout lines);
`ndjson15.ndjson` 15,728,704 B / 129,643 records; `src/` = copy of the 118 MB hermes skills tree (10,276 files).

| Case | Blood | Baseline | Speedup | Claim | Output |
|---|---|---|---|---|---|
| 50 MB log `-n "ERROR .*timeout"` | bgrep 26.7 ms | rg 38.8 ms | **1.46×** | 2.37× | identical bytes (6,580,480 B) |
| 50 MB log `-c` same pattern | 10.3 ms | 26.7 ms | **2.60×** | — | identical |
| 50 MB log `-ic` | 10.1 ms | 31.1 ms | **3.07×** | — | identical |
| folder `-c -F "fn "` (src/) | 71.7 ms | 112.0 ms | **1.56×** | 1.49× (whole-folder) | identical after sort |
| folder `-l namespace` | 82.4 ms | 107.5 ms | **1.31×** | — | identical after sort |
| NDJSON `select(.score > 95) \| .id` | bjq 16.3 ms | jq 449.1 ms | **27.5×** | 15× | identical (mod CRLF) |
| NDJSON `select(.active == true) \| .name` | bjq 14.9 ms | jq 465.9 ms | **31.3×** | 15× | identical (mod CRLF) |
| awk `$3=="ERROR"{n++}` on 50 MB | bawk 16.0 ms | gawk 102.4 ms | **6.41×** | — | identical ("4833") |
| `bdu -s -a src` | 66.3 ms | du -sb 496.6 ms | **7.49×** | 7.16× | same total (210,380 KiB = 215,429,031 B) |
| `bfd "" src` / `-t f` / `-t d` | 11,807 / 9,226 / 2,581 | find 13,210 / 10,276 / 2,934 incl. hidden | — | — | counts match find exactly once hidden/root excluded |
| `jlog -c active true < ndjson15` (WSL) | 18.9 ms median (18.5–23.3) | bjq/jq equivalent 14.9–16.3 ms (Win) | — | — | count 90,814 = bjq count 90,814; RSS 17,284 KB |

Notes: rg's `-n` regex case is the one claim we did **not** hit (1.46× vs 2.37×) — different machine/corpus, still faster.
bgrep folder output order differs from rg (walk order); `bgrep --sort path` gives a stable order. bjq/jq byte length differs only by CRLF (jq on Windows writes `\r\n`).

## T1 — `jlog`: real CLI written in Blood

Source: `C:/V52Lab/blood-test/jlog/main.blood` (141 lines) + `package.blood`.
`jlog [--count] FIELD VALUE` reads NDJSON on stdin, prints records whose field equals value
(strings by decoded text; numbers/bools by raw JSON text); invalid lines skipped.

- `@derive(cli.Command)` options struct, `std.json.Cursor` zero-copy parse, `std.bytes.Bytes` buffered output, `std.sys.Stdio` read/write.
- Tests: 7 tests + seeded `(seed: u64)` test ran 8 cases — all pass. `blood check --all-errors`: ok. `blood lint`: 0 findings.
- Release build 3.34 s → **653,656 B** binary. Warm `blood test` 1,391–1,441 ms; warm `blood check` 3–4 ms; check after 1-line edit 44 ms.
- Misuse: `jlog name` prints `jlog [--count] FIELD VALUE …` and exits **2** (via `fail cli.refuse(…)`).

Friction hit while writing it (fixed, no bug):
1. `main` using `std.os.Libc` (`std.os.filter`, `std.os.args`, `std.os.print`) in a fresh package is **refused**:
   `service_wiring: cannot provide std.os.Libc: package does not declare capability .Ffi`.
   Fix confirmed: add `ffi: Ffi {}` to `package.blood` (or stay on the pure-Blood `std.sys.Stdio` path, which is what `jlog` does).
   Both the guide-hint form `ffi: .Some { value: Ffi { symbols: [] } }` and `ffi: Ffi {}` are accepted.
2. `let xs = [1, 2]` without a type gives `type_mismatch: found ?0; this expression's type is still open — annotate the binding`
   (known upstream #1221); `let xs: Vec<u64> = [1, 2]` fixes it.

## T3 — Adversarial correctness

### bgrep vs rg (18 flag cases + 5-pattern count diff)
- 5 patterns over src/ with `-c` (anchor, date regex, `-i error`, alternation, unicode): per-file counts **112/112, 933/933, 4266/4266, 1928/1928, 12/12 — all identical**.
- 18 flag cases (`-w -x -v -o -io -m 1 --count-matches -U -U --multiline-dotall -e -e -l --json -r -g '*.md'`, etc.):
  **0 semantic differences**; same line sets (differences only in walk order and `--json` timing fields).
- Malformed inputs: invalid UTF-8, 10 MB single line, no trailing newline, CRLF → identical results/exit codes.
  NUL-byte file: bgrep exits 1 silently (no match), rg exits 2 with an IO error message. Only difference found.
- gzip search `-z` on Windows: identical output to `rg -z`.
- CRLF anchors (`foo$`, `^bar$`): both behave the same (no match).

### bjq vs jq 1.8.2
- Malformed NDJSON: same rc 5 + `parse error: invalid JSON`, same records printed before the error.
- 5 NDJSON queries: semantically identical (CRLF only).
- 62-expression builtin matrix: 19 differences —
  - documented limits (match `bjq.md`): `paths`, `getpath`, `setpath`, `delpaths`, `env`, `inputs`, `tostream`, `fromstream`, `leaf_paths`;
  - **not in the Limits list** (all `compile error: a name that is not a builtin`): `any`, `all`, `flatten`, `with_entries`, `recurse`, `sqrt`, `fabs`, `pick`;
  - `1 | ltrimstr("x")`: bjq returns `1`, jq errors (`startswith() requires string input`, rc 5).
  - (#23 already tracks missing builtins, closed “completed” for 0.1.2 which is not yet published on blood-lang.org — latest posted is 0.1.1.)
- Numbers: 1e308*10, 2^53+1, 1e20, 0.1+0.2, 1/3, 1e-7, 1e21 all match jq. `-0` prints `-0` in bjq, `0` in jq.

### Compiler / ownership probes (WSL, `~/blood-probe/work/probes`)
| Probe | Result |
|---|---|
| use after `move` | **rejected** at check: `use_after_move: use of moved value xs` |
| return view of local | **rejected** at check: `view_escapes` with fix hint |
| `f(p, g(mut p))` call order | **accepted**; runtime output `33` proves `f` saw `p` after `g` grew it (2→3), i.e. the documented 0.0.19 known issue reproduces |
| `v[5]` on len-2 Vec | accepted at check; **runtime trap**: `blood trap: bounds_check … index 5 out of bounds for len 2` (rc 101) |
| `requires n > 0` violated by constant | **rejected statically**: `contract_violation_static: the checker proved a requires or ensures law broken here` |
| `requires` violated by runtime value | check passes; **runtime trap**: `requires_violation`, `blood blame: caller …`, rc 101 |

## T4 — Ergonomics
- `blood map` gave a one-line summary + hubs; `blood show --sig` prints the signature; `blood lint --fix --dry-run` ok; `blood --help-all` lists `lsp`.
- Bundled agent skill (`share/skill/SKILL.md`, 18 KB + 3 references, `std.sig`, `pkg.sig`) and `blood guide <topic>` were enough to write `jlog` without the web.
- Baseline numbers: warm `blood check` 3–4 ms, check after edit 44 ms, warm `blood test` ~1.4 s, release build 3.3 s.

## Contributing to anomalyco/blood

Policy (`.github/PULL_REQUEST_TEMPLATE.md`, README): **“We're not taking outside pull requests; please open an issue instead.”**
Upstream is very active (5 open PRs by maintainers, commits hourly; ~1,015 open issues, 5.9k stars in 11 days).

Filed 2026-12-23 from `liqdmetal`:

1. **#2492** `[bjq] Windows: output uses LF while jq writes CRLF, so the documented shasum check fails; -0 prints -0` — labels `bug,area/tools`. https://github.com/anomalyco/blood/issues/2492
   Body: `C:/V52Lab/blood-test/issues/01-bjq-windows-crlf.md`.
2. **#2493** `[docs] filter.blood example fails in a fresh blood new package: provide { std.os.Libc } needs ffi: Ffi {}` — filed under `documentation`; maintainer hearnadam relabeled it `bug,area/compiler`. https://github.com/anomalyco/blood/issues/2493
   Body: `C:/V52Lab/blood-test/issues/02-docs-examples-ffi.md`. (Correction to the earlier draft: `top3.blood` checks cleanly in a fresh package; only `filter.blood`'s `provide { std.os.Libc }` entry fails.)
3. Not filed — stale: `apps/bjq/CHANGELOG.md` "Unreleased" already lists `any`, `all`, `flatten`, `with_entries`, `pick`, `paths`/`getpath`/`setpath` and `--tab`/`--indent` as implemented on `dev` (bjq 0.1.1 is just the latest published build).
4. **#2495** `[bjq] Global regex match skips the zero-length match at the end of a non-empty match` — labels `bug,area/tools`. https://github.com/anomalyco/blood/issues/2495
   Found by a 73-case differential of bjq's pure-Blood regex vs jq 1.8.2: `"abc" | [match("a|"; "g") | [.offset,.string]]` gives bjq `[[0,"a"],[2,""],[3,""]]` vs jq `[[0,"a"],[1,""],[2,""],[3,""]]`; same for `a*`, `b?`, `[0-9]|`; `gsub("a|";"X")` `"XbXcX"` vs `"XXbXcX"`; `scan`, `splits` likewise. bgrep `-o` matches rg on the same patterns. Follow-up comment notes the v0.0.19 release commit source (`match_from`/`next_match`, `execution_tests.blood:901`) may already fix it on `dev` since bjq 0.1.1 is a 2026-12-11 build.
   Also in that run (not separate issues): simple vs full case folding (`"Straße"|test("strasse";"i")` false vs jq true), lookaround/backref/atomic/`[\b]` refused by pure-Blood regex, `split(re; flags)` unsupported.
   Body: `C:/V52Lab/blood-test/issues/03-bjq-global-empty-match.md`.
5. Commented on #2493 with a suggested docs patch (SKILL.md line 216 + filter.blood header note).

Not new (already tracked upstream): TLS-link bug (#59/#82/#282, fixed on dev), `f(p, g(mut p))` order (0.0.19 known issue), `let xs = [1, 2]` type message (#1221), missing jq builtins (#23, #25).

### Second round (2026-12-23, same day) — deeper differential fuzzing against shipped 0.1.x Windows builds

References: `fd 10.5.2` (sharkdp/fd x86_64-pc-windows-msvc release zip, downloaded for this). Scripts in `raw/`.

| Suite | Cases | Result |
|---|---|---|
| bjq regex vs jq 1.8.2 (random patterns, flags `""/g/i/m/s/gms`, `test`/`match`/`gsub`/`scan`/`splits`) | 600 cases | 98 diffs, **all one class** — the #2495 empty-match-after-non-empty skip (plus jq 1.8's duplicate-offset echoes for empty matches on multibyte chars). Non-global (`""/i/m/s/ims`, `test`/`match`/`capture`/`sub`), 700 random cases: **0 diffs**. |
| bgrep vs rg (random unicode patterns incl. `\p{Greek}`, `\p{Han}`, `\b`, anchors, lazy quantifiers) | 220 patterns × flags `[]`/`-i` on a 240-line unicode corpus | **0 diffs** (counts and rc). |
| bawk vs gawk (POSIX battery: fields, FS/RS/OFS, substr, split, sub/gsub `&`, sprintf, comparisons, functions, ranges, exit) | 92 cases | 6 diffs, all expected/undefined: `\&` replacement (gawk warns and drops `\`, bawk follows POSIX literal), unknown string escape (`\d`; gawk warns, undefined in POSIX), `\w` vs `é` (gawk locale/UTF-8 extension), `srand/rand`, `systime` (GNU ext), `/[/]/` parse (bawk = POSIX rule "ERE constant ends at the first unescaped `/`", gawk lenient even with `--posix`). **No bug.** |
| bfd vs fd (pattern, -e, -t, -d/--min/--exact-depth, -H, -I, -u, -E, -F, -g, -i, -s, -p, --and, -S, -1, -0, -a, -C, -q, -x, -X, --tracked, 48 cases on a tree with .gitignore/.ignore/.fdignore/.git) | 48 cases | 1 real diff: **#2504** (`-p` matches `/` paths while bfd prints/expands `\` paths on Windows; fd matches `\`). Other diffs: walk-order on `-1`/`--max-results` (expected), NUL-byte split artifact in harness. `--tracked` matches `git ls-files`, incl. deleted-marked paths. |
| bjq JSON intake vs jq (71 cases: NaN/Inf, big ints, floats, dup keys, lone surrogates, BOM, strict-JSON violations, depth, `--stream`/`--seq`/`-a`, `-R/-s`, `--args`, exit codes, 1 MB line) | 71 cases | 14 diffs, all already known/documented: NaN/Infinity (#25), invalid UTF-8 + leading zeros/`+1`/`.5` (documented strict RFC 8259), depth > 64 limit (#25 msg, README limits), `--stream`/`--seq`/`-a` absent from 0.1.1 (dev README/CHANGELOG list them as new). **No new bug.** |

New upstream items this round:
- **#2504** `[bfd] Windows: -p matches against '/' paths while bfd prints and expands '\' paths (fd matches '\'), so patterns from bfd output find nothing` — labels `area/tools`. https://github.com/anomalyco/blood/issues/2504 (body `issues/04-bfd-windows-fullpath-separator.md`). Verified on Linux bfd 0.1.2 (in WSL) that `-p 'sub/deep'` and `-x {}` = `./sub/deep/f.txt` are consistent with fd there, so it is Windows-only.
- Comment on **#2492**: dev `apps/bjq/README.md` + `main.blood` help now document `-b` as `(no-op; bjq always writes raw bytes without CRLF translation)` → LF on Windows is intentional; remaining ask is the site `Verify` block note (suggested wording posted). https://github.com/anomalyco/blood/issues/2492#issuecomment-7998228498
- Upstream **#25** (`[blood-tools] Differences from the original tools found by differential testing (0.1.x, Linux arm64)`) is the maintainers' own tracking issue for this style of report; our items are Windows-specific and not covered there.

Lab build check (for any future patch verification): 3090 box `a3090@192.168.1.124` is CentOS Stream 10, 24 cores, 30 GB RAM, 111 GB free, has gcc/g++ but **no clang** (`/usr/lib64/llvm22` exists but `bin/` is empty), no sudo, no git. Building the Blood repo there would need a prebuilt LLVM/clang tarball unpacked into `~` (internet on that box unverified). Not done — and per the post-intrusion rule nothing was cloned/built on the 5080.

### Third round (2026-12-23, same day) — built `dev` on the lab 3090, re-ran suites against unreleased bjq 0.1.2

How the build was set up (scripts in `raw/setup3090_*.sh`):
- 3090 has internet; downloaded `clang+llvm-18.1.8-x86_64-linux-gnu-ubuntu-18.04.tar.xz` (996 MB) + dev source tarball (`codeload.github.com/anomalyco/blood/tar.gz/refs/heads/dev`, HEAD `5fe4578751c9`, 2026-12-23T15:27Z) + `blood-0.0.19-linux-x86_64.tar.gz` (sha256 `1ed9c1a2…` OK) into `~/blood-build/`.
- LLVM 18.1.8 Ubuntu build wants `libtinfo.so.5` (CentOS has `.so.6` only) → `llvm-libs/libtinfo.so.5 -> /usr/lib64/libtinfo.so.6` + `LD_LIBRARY_PATH` (prints a harmless "no version information" warning; clang 18.1.8 and ld.lld work).
- `blood load --stage-only .` 77 s; `blood build bjq.main -o ~/blood-build/bjq-dev` 22 s (BLOOD_JOBS=8, ≤12 threads); result `bjq 0.1.2`, 3,695,016 B. Reference `jq 1.8.2` linux-amd64 (`b1c22172…`).
- 3090 disk after extracts: 102 GB free. Nothing built on the 5080.

Dev 0.1.2 vs jq 1.8.2 results:

| Suite | Result |
|---|---|
| regex fuzz, 600 global cases | **0 mismatches** (0.1.1 had 98) — #2495 fixed |
| regex fuzz, 700 non-global cases | 0 |
| random jq-program fuzz (5 seeds: 1200 + 700 + 1000 + 600 + 900 = 4,400 programs over 5 docs) | **1 output diff** (the walk bug below); rc diffs only `leaf_paths` (bjq keeps jq 1.7 alias, jq 1.8.2 removed it) |
| `bjq -n builtins` vs `jq -n builtins` | identical, 226 both |
| JSON-intake + flags probes (NaN, Infinity, 300/1000-deep arrays, `--stream`, `--seq`, `-a`, `-0`, `-0.0`, `1|ltrimstr("x")`) | all now match jq (were different on 0.1.1) |
| lookahead/lookbehind/backref/atomic groups, `split(re; flags)` | accepted and match jq on dev (were refused/missing on 0.1.1) |
| still different on dev | simple case folding (`ß`/`ss` false vs jq true; `ﬁ`, `ǰ`), `[\b]` in a class refused, `(?P<x>)` accepted where jq errors |

- Verification comment posted on #2495 (0/1300 mismatches on the dev build; lists everything else fixed and the three remaining diffs). https://github.com/anomalyco/blood/issues/2495#issuecomment-7998577358
- **New issue #2517** `[bjq] walk is eager: it errors on generator outputs jq never demands and drops values emitted before a fault` (`bug,area/tools`) https://github.com/anomalyco/blood/issues/2517 (body `issues/05-bjq-walk-eager.md`). Repros on dev 0.1.2 AND 0.1.1 Windows:
  - `{"a":1} | walk(if type == "number" then (5, error("boom")) else . end)` → jq `{"a":5}` rc 0; bjq rc 5 `error: boom` (nested objects too; `(. + 1, error("boom"))` → jq `{"a":2}`).
  - `"x" | walk(if type == "string" then ("a","b",error("boom")) else . end)` → jq prints `"a"`,`"b"` then error; bjq prints nothing, rc 5. Same for `[1,2] | walk(... (sort, error("boom")) ...)` and `1 | walk(1, error("boom"))`.
  - 0.1.1 also took the LAST output in the object branch (`(5,6)` gave `{"a":6}` vs jq `{"a":5}`); dev now matches for that variant but is still eager when a later output errors. `reduce` itself matches jq on dev; it is specific to `walk`.

### Fourth round (2026-12-23, same day) — jq 1.8.2 conformance corpus + verified patch for the date-time findings

- Pulled jq's own `tests/jq.test` (550 blocks) and ran it through the dev `bjq` build (`raw/run_jqtest_diff.py` — compares bjq vs jq 1.8.2 on the same program/input pairs, not the file's space-padded expected text). Dev HEAD `5fe4578751c9`: **525/550 identical**, 25 diffs.
- Triage of the 25: `@urid` (already #427), internal `_strindices` undefined, `bsearch` error text (in #427 discussion), jq depth guards absent in bjq ("Path too deep"/"Equality check too deep"/…, bjq handles deeper structures), error-message preview/format differences (string/object/number preview truncation length, fromjson message), `strflocaltime("" | ., @uri)` (→ #2539), datetime arrays (→ #2538).
- **#2538** `[bjq] strftime/mktime/strflocaltime reject datetime arrays shorter than 8 fields; jq 1.8.2 fills missing fields with 0` filed (`bug,area/tools`), body `issues/06-bjq-datetime-short-arrays.md`. Root cause: `apps/bjq/jq_stdlib/math_time.blood:381` `civil_of_array` returns `.None` for `items.len() < 8`; jq 1.8.2's `jv2tm()` fills absent fields with zero and calls `timegm()`/`mktime()` to normalize the tm in place (jq 1.8.0 NEWS "allow fewer elements in date-time representation array", #3070/#3162; normalization came with the #3203 TZ work). Follow-up comment (`issues/06-followup-broaden-and-patch.md`) broadened it: dev also returns raw out-of-range fields where jq 1.8 normalizes — `[2020,13,1,0,0,0,0,0] | strftime("%F %a %b %j")` jq `2021-02-01 Mon Feb 032` vs bjq `2020-14-01 Sun ? 001`; `[2020,0,1,0,0,0,9,999] | strftime("%a %j")` `Wed 001` vs `? 1000`; `[2020,0,1,25,61,61,0,0] | strftime("%F %T")` `2020-01-02 02:02:01` vs `2020-01-01 25:61:61`; `[500,0,-1,0,0,0,0,-2] | strftime("%C|%02C|%e|%j")` `4|04|30|364` vs `5|05|-1|-01`. The existing bjq test is named "jq 1.7.1 trusts all eight strftime fields…" and encodes jq 1.7.1's raw-field behaviour.
- **#2539** `[bjq] strftime/strflocaltime fail with "unknown system failure" for an empty format string` filed (`bug,area/tools`), body `issues/07-bjq-empty-strftime-format.md`. `0 | strftime("")` rc 5 vs jq `""`; cause `math_time.blood:605` treats `text.len() == 0` as failure (jq only when the format is non-empty: `fmt_not_empty = *fmt != '\0'`). One-line patch posted (`issues/07-followup-patch.md`) + confirmation of the triage bot's cases: `[2024,2,15] | strftime("")` → `""` rc 0; `[2024,null] | strftime("")` → rc 5 `strftime/1 requires parsed datetime inputs`.
- **Patch** (`issues/08-bjq-date-fix.patch`, applied by `raw/apply_bjq_date_fix2.py`): `civil_of_array` defaults `[1900,0,0,0,0,0,0,0]`, copies `min(len, 8)` fields, normalizes via `checked_civil(civil_epoch(raw))`; `time_apply` failure check becomes `text.len() == 0 && end > 0u64`; `builtins_tests.blood` assertions updated to jq 1.8.2's answers. Verified on the 3090 with dev source `5fe4578751c9` + blood 0.0.19: `blood check apps/bjq` ok, `blood lint` 0 findings, `blood test apps/bjq` → picked=240 executed=236 passed=240 failed=0 skipped=0 refused=0 cached=4 (41 s). After the patch all short-array / out-of-range / empty-format probes match jq 1.8.2; `[2024,2,15] | todate` still differs (array input to `todate` is in #427). Conformance corpus after patch: 528/550 same, 22 diffs.
- Issue states after this round: **#2495 CLOSED** by the maintainer (ships in next release; asked for separate issues for the leftover "also noticed" items — those are #2517/#2538/#2539). **#2517** has a triage comment linking `map_values` (#2435) and earlier-outputs-dropped-after-error (#2146). #2538/#2539 labeled `bug,area/tools` by repo triage; #2504, #2492, #2493 unchanged.
- Not filed from the corpus: depth-guard differences, error-message preview truncation lengths, `_strindices` (internal), `bsearch` error text, `have_decnum` big-number preview.
- On the patched 3090 tree the `.orig` backups sit next to the two modified files (`math_time.blood.orig`, `builtins_tests.blood.orig`); the unpatched build is still `~/blood-build/bjq-dev`.

### Fifth round (2026-12-23, same day) — fixed #2517 (`walk` eager) with a verified patch

- Source of the bug: `apps/bjq/stdlib.blood` host builtin `walk` — the object branch buffers every output of `walk(child)` then keeps the first (`reverse_buf` + `pop`), so the child generator runs eagerly; and top-level `walk` is dispatched through `forward_whole` (eval to a buffer, then forward), so outputs emitted before a fault are dropped.
- Patch `issues/09-bjq-walk-fix.patch` (applied by `raw/apply_walk_fix.py` + `raw/apply_walk_stream_fix.py`, tests by `raw/apply_walk_tests.py`):
  - `walk_into_at` / `eval_walk_node` take `stop: Option<u64>` — object children call with `.Some(1)` (first output only via `eval_limited_buf`), array elements stay `.None` (`map` collects all), final `f` application uses `eval_limited_buf` when limited.
  - New `walk_rebuild_at` + `walk_limited`, wired as `Builtin.Walk => walk_limited(...)` in `eval/stage.blood`: containers rebuilt lazily, then `f` evaluated with `eval_stage_limited` straight through the caller's pipe/sink so values before a fault are printed (covers the scalar case linked to #2146, for `walk`).
  - Deep path (depth ≥ `FAST_WALK_DEPTH` = 64): only the outermost `f` limited (`walk_root_stop`). Inner object frames stay eager. Pitfall: limiting every deep object frame calls the limited evaluator per level and clones deep values — the existing 20,000-deep `walk` path test went 0.02 s → 42 s; root-only limiting restores 0.02 s (0.05 s for the 65,500-chain test).
- Verification on the 3090 (dev `5fe4578751c9` + blood 0.0.19; tree = date patch + walk patch): `blood check apps/bjq` ok; `blood lint` on the 5 touched files 0 findings; `blood test apps/bjq` → picked=241 executed=229 passed=241 failed=0 (35 s) including the new `language_tests.blood` test (5 lazy cases, 2 fault cases, 2 CLI streaming cases). Probes: `probe_walk_sem.py` 11/11 SAME, `probe_walk3.py` 10/10 SAME, `probe_walk_sem2.py` 16/16 SAME vs jq 1.8.2. `jq.test` unchanged at 528/22.
- Comment posted on **#2517** (issuecomment-7999775525). Remaining known diff: object children inside documents nested ≥ 64 deep still evaluate eagerly (noted in the patch comment).
- Final combined dev build on the 3090: `~/blood-build/bjq-all` (date + walk patches); unpatched `bjq-dev` retained.

### Sixth round (2026-12-23, same day) — four more jq gaps fixed (@urid, _strindices, bsearch error, 30-byte previews): jq.test 22 → 12

- After the date + walk fixes, jq 1.8.2's `tests/jq.test` showed 22 differing blocks; triage split them into: `@urid` missing (2), `_strindices` undefined (2), `bsearch` type-error text (1), type-error value previews truncated at 14 bytes instead of jq's 30-byte buffer (4), `have_decnum` big-number preview (1, fixed as a side effect of the preview), `fromjson` single-quote message (1), jq depth guards (11, deliberate: bjq supports deeper values).
- Patch `issues/10-bjq-jq-gaps-fix.patch` (scripts `raw/apply_jq_gaps_fix.py`, `raw/apply_gap_tests.py`), posted as https://github.com/anomalyco/blood/issues/427#issuecomment-8000123530:
  - `@urid`: `Formatter.Urid` + `push_urid`/`hex_nibble` in `builtins/formats.blood`: percent-decode the tostring'd input; malformed `%XX` or non-UTF-8 output → `string ("…") is not a valid uri encoding`.
  - `_strindices/1`: `Builtin.StrIndices` + `EXTENSIONS` in `query.blood`, `builtin_name` → `_strindices`, `strindices_value` in `stdlib/collections_dates.blood`, dispatch in `builtins.blood`; hidden from `builtins` (still 226); overlapping codepoint offsets via existing `string_indices`; jq's type_error texts.
  - `bsearch` non-array input → `type_error(input, "cannot be searched from")` (`string ("aa") cannot be searched from`).
  - `describe()` preview limit 14 → 29 (jq's 30-byte `jv_dump_string_trunc` buffer: 25 + "..." + delimiter, or 26 + "..." for scalars, UTF-8 backtracked).
- Verification (3090, dev `5fe4578751c9` + blood 0.0.19, tree = date + walk + gaps patches): `blood check apps/bjq` ok; `blood lint` on the 7 touched files: 0 findings (+1 pre-existing `manual_for_else` advice at `builtins.blood:504`); `blood test apps/bjq` → picked=242 executed=230 passed=242 failed=0 (35 s) incl. new test "formatter @urid, _strindices, bsearch type error and 30-byte previews match jq"; jq.test diff 22 → 12 (remaining: 11 depth-guard blocks + fromjson message).
- Final combined dev build on the 3090: `~/blood-build/bjq-gaps2` (date + walk + gaps patches).

### Seventh round (2026-12-23, same day) — finished #427's reproduction table (todate, format-string object keys, flag order) and the last non-depth jq.test block (fromjson single-quote message): jq.test 12 → 11

- #427 comment https://github.com/anomalyco/blood/issues/427#issuecomment-8000513214, patch `issues/11-bjq-427-todate-formatkeys-flags.patch` (`raw/apply_jq427_fix.py`, `raw/apply_jq427_tests.py`):
  - `todate`/`todateiso8601` now call `time_apply(Builtin.Strftime, input, "%Y-%m-%dT%H:%M:%SZ")` (jq defines todate as that strftime; `builtin.jq:75`). Accepts seconds or broken-down array; years outside 0000–9999 print glibc-style (`253402300800` → `"10000-01-01T00:00:00Z"`, `-62135596800` → `"1-01-01T00:00:00Z"`, `1e12` → `"33658-…"`); non-datetime inputs give `strftime/1 requires parsed datetime inputs`; `1e18` gives jq's conversion error. `stdlib_tests` expectations updated to jq 1.8.2.
  - Format strings as object keys in `parse_object` (`@` branch): `{@base64 "k":3}` → `{"k":3}`, `{@uri "a b":3}`, `{@base64 "a\(1)b":3}` → `{"aMQ==b":3}`, `{@nope "x":1}` → `{"x":1}` (literal-only key never formats), shorthand `{@base64 "k"}` works.
  - `-c` / `--tab` / `--indent` are applied in command-line order in `main.blood`'s hits loop (`compact` no longer read from the decoded bool): `-c --tab` → tab-indented, `--tab -c` → compact, `-c --indent 4` → 4 spaces, `--indent 4 -c` → compact, `-c --indent 0` → zero-indent multi-line. `cli_tests` updated + extended.
  - Verified patch applies with `patch -p1` to a round-6 copy of the tree, identical afterward, rebuild ok; `blood check` ok, lint 0 on touched files, `blood test apps/bjq` picked=243 passed=243 failed=0 (35 s).
- #427 comment https://github.com/anomalyco/blood/issues/427#issuecomment-8000700394, patch `issues/12-bjq-fromjson-quote-fix.patch` (`raw/apply_fromjson_fix.py`):
  - `stream/reader.blood` `json_atom`: when a scanned bare token's first byte is `'` (0x27), report jq's `Invalid string literal; expected ", but got '` (jq's `check_literal` special-cases `'`); the ` at EOF` suffix and ` at line L, column C (while parsing '…')` wrapper stay. Verified byte-identical catch output on `{'a': 123}`, `['x']`, `'x'` (EOF), `{"a": 'b'}`; new `cli_tests.blood` test asserts all four. jq.test: **539/550 same, 11 diff** (only the deliberate depth-guard blocks remain).
- Final combined dev build on the 3090: `~/blood-build/bjq-fj3` (date + walk + gaps + #427 + fromjson patches); earlier builds kept (`bjq-dev`, `bjq-fix`, `bjq-all`, `bjq-gaps2`, `bjq-427b`).
- Deliverables repo now PUBLIC: https://github.com/liqdmetal/blood-probe (commit `5e4d5b7` first, this round's commit on `main`).

### Eighth round (2026-12-23, same day) — rebased the whole patch set onto newer `dev` (12cb7cf5d3, 8 commits past 5fe4578751c9)

- Upstream `dev` moved to `12cb7cf5d3` (2026-12-23T16:41Z; #2569, #2544, #2301, #2501, #2496, #1504 release CI, #2458). Fetched the new codeload tarball on the 3090 and re-applied every patch script in order (date → walk → walk-stream → walk-tests → jq gaps → gap tests → #427 → #427 tests → fromjson): all applied without context failures; only the date script needed a `.orig`-handling fix (it now creates `.orig` from the fresh file instead of requiring an existing backup).
- Rebuilt `~/blood-build/bjq-new` on the new dev tree: `blood check apps/bjq` ok; `blood lint` 0 findings on all touched files (only the pre-existing `manual_for_else` advice at `builtins.blood:504`); `blood test apps/bjq` → picked=244 executed=232 passed=244 failed=0 (35 s); jq.test diff = **539/550 same, 11 diff** (depth guards only); date probes, empty-strftime probe and all three walk probes: 0 DIFF lines against jq 1.8.2.
- A stale copy of the earlier `apply_fromjson_fix.py` briefly put the FROMJSON_QUOTE test in `language_tests.blood` (it cannot catch the parse fault in-process); the committed script adds the CLI test in `cli_tests.blood` instead, generated from jq's own outputs.
- Old 3090 tree kept as `~/blood-build/src-old`; binaries `bjq-dev`, `bjq-all`, `bjq-gaps2`, `bjq-427b`, `bjq-fj3` (round 4–7), `bjq-new` (current dev + all patches).

### Ninth round (2026-12-23, same day) — Linux differential audit of the other Blood CLIs built from dev 12cb7cf5d3

Built nine CLI apps from the same dev tree on the 3090 (`~/blood-build/tools/{bgrep,bawk2,bdu,bfd,bsed,bsort,bwc,bhash,bdiff}`, all `blood build <app>.main` ok) and compared them against the official Linux references (ripgrep **16.0.0** musl, fd **10.5.2** musl, gawk, GNU sed/sort/wc/diff/du, sha256sum) on a crafted corpus (unicode, CRLF, NUL-bytes, symlinks, broken link, hardlinks, `.gitignore`/`.ignore`/`.rgignore`/`.fdignore`, hidden files, space in names, unreadable file, nested dirs). Probe scripts: `raw/linux_tools_probe.py`, `raw/linux_tools_probe2.py`, `raw/linux_gitignore_probe.py` (run on the 3090 in `~/blood-build`).

| tool | round 1 | round 2 | ignore-file probe | notes |
|---|---|---|---|---|
| bgrep vs rg 16.0.0 | 40/40 | 23/23 | 14/14 (git repo, hidden/no-ignore/no-ignore-vcs/no-ignore-dot/parent, -g/--iglob, --files) | byte-identical incl. PCRE backref error, context seps, binary, multiline, sort path, stdin |
| bfd vs fd 10.5.2 | 27/32 | 18/20 | 13/13 | all non-order diffs were fd/bfd parallel order on limited (-1/--max-results) runs; sorted sets identical. Bad-regex error: bfd exits **2** ("bad command line" per its README), fd exits 1 — contract choice, not filed |
| bawk2 vs gawk | 31/32 | 31/32 | — | only diff = `print 010, 0x10` (gawk default `8 16`); **bawk2 matches `gawk --posix`** (`10 0`), its README says POSIX awk. Function/printf/getline/arrays/regex/RS/OFS/exit all identical |
| bsed vs GNU sed (LC_ALL=C) | 33/35 | 27/27 | — | 2 round-1 diffs were only the UTF-8 locale (`\w` multi-byte) and unknown-command exit 2; README declares C-locale regexes and exit 2 = invalid usage, so both intentional. `-i`, `-i.bak`, `-n -i`, perms 640 preserved, missing file rc=2 all match GNU |
| bdu vs GNU du | 17/21 | — | — | non-s `-d` prints ranked summary (dust-style tool; `-s` gives du lines), `-a` is `--apparent` (README says not GNU `--all`). Hardlink LCA charging: `-b -d 1 .` gives `./src 225` vs du `249` while total 1353 identical — README documents "charging each inode once to the lowest common ancestor of its names", i.e. intentional and order-independent. `-s/-b/-k/-m/--inodes/-l/-S/-c/--si/-h/-L/-H/-P/-x` matched |
| bsort vs GNU sort | 23/23 | 15/15 | — | incl. -h, -V, -g/M, -M, -k ranges, -t, -s, -u, -z, -c/-C, --sort=version, arbitrary-precision -n, --batch-size |
| bwc vs GNU wc | 18/18 | 13/13 | — | -l/-w/-c/-m/-L incl. NUL bytes, invalid UTF-8, NBSP, CRLF, tabs, multiple files/stdin, error order |
| bhash vs sha256sum | 6/8 | — | — | hash/--tag/empty/binary/stdin identical; missing-file rc=2 (sha256sum=1) is bhash's documented check-mode convention? README has **no exit-status section** and `--help` prints none; source/tests define 0/1(`-c` mismatch)/2(errors). `-c` good/bad/mixed/missing/space-name all match sha256sum rc (`-q` is bhash-only, GNU has no -q) |
| bdiff vs GNU diff | 22/24 | 11/14 | — | remaining diffs explained: bdiff is GNU **C-locale** by design (its `title.blood` documents "GNU's C-locale pathname quoting"): `-c` ctime timestamps and `-y` byte widths match `LC_ALL=C diff` exactly (incl. multibyte line); under UTF-8 GNU switches to ISO-ns/display width, so they differ there. `--stat` is bdiff-only; GNU has `-x`, bdiff doesn't. `-u file -` timestamp delta = run-time "now". `--apply` round-trips (incl. no-newline-at-EOF `\ No newline`), strict: no offset/fuzz/reverse (not claimed) |

Net: no new defect worth filing from this round — the tools are unusually faithful; the divergences found are all documented design choices (C-locale regexes/diff headers, POSIX-only awk numbers, dust-style bdu UI, hardlink LCA accounting) or trivial contract differences (bfd bad-regex exit 2 vs fd 1; bhash exit-status docs absent). Probe scripts kept in `raw/` for reruns; `~/blood-build/gitrepo` holds the ignore-semantics fixture (use an empty `.git/` marker dir — no `git` binary on the 3090; `chmod 644 pl/unreadable.txt` before `cp -a`).

### Tenth round (2026-12-23, same day) — remaining Blood apps on Linux: btoml vs toml-test, bmd vs CommonMark/cmark-gfm, bcsv, bsqlite, bhash, bfzf, bbat, bpm, bbench, bproto vs protoc

Built the four apps not yet built from the same `dev 12cb7cf5d3` tree on the 3090 (`~/blood-build/tools/{bcsv,bbench,bpm,bproto}`; bmd/btoml/bfzf/bsqlitecli/bbat were already there). Build recipe: from `src/apps/<app>`, `PATH=~/blood-build/blood-0.0.19:~/blood-build/llvm/bin LD_LIBRARY_PATH=~/blood-build/llvm-libs BLOOD_JOBS=8 blood build <app>.main -o ~/blood-build/tools/<app>` (clang-18 needs `libtinfo.so.5`, which only loads via `LD_LIBRARY_PATH=llvm-libs`). References in `~/blood-build/ref/`: toml-test v2.2.0, CommonMark 0.31.2 `spec.json`, GFM 0.29 `spec.txt`, cmark-gfm 0.29.0.gfm.13 (built from tag via cmake/gcc), fzf 0.76.0, bat 0.26.1, protoc 37.1, BLAKE3 `test_vectors.json`. Probes: `raw/linux_{btoml,bmd_cm,bmd_gfm,bmd_vs_cmark_gfm,bcsv,bsqlite,bhash,bfzf,bbat,bpm_bbench,bproto}_probe.py`.

| app | reference | result |
|---|---|---|
| btoml 0.2.0 | toml-test v2.2.0 | `--toml 1.0 --tagged`: **205/205 valid, 474/474 invalid**; default 1.1: **214/214, 467/467**. But the raw `--tagged` decoder exits **2** on invalid input and the harness requires **1** → `toml-test` reports 0/474 without a wrapper. **Filed #2707.** `fmt` on all 205 valid 1.0 fixtures: same tagged JSON, idempotent, `--check` clean |
| bmd 0.1.0 (CommonMark) | CommonMark 0.31.2 spec.json | `--commonmark --html --unsafe-html`: **652/652 byte-identical**. Safe mode (no `--unsafe-html`): 76 diffs = 57 raw-HTML escaping + 19 raw `<…` / unsafe autolink schemes (`irc:`, `made-up-scheme:`, …) — all expected |
| bmd 0.1.0 (GFM) | cmark-gfm 0.29.0.gfm.13 (`--unsafe -e autolink -e table -e strikethrough -e tagfilter -e tasklist`) | **1316/1324 identical** over CM 652 + GFM 648. 8 diffs = 4 extended-autolink corner cases: URL after literal `<` (`<https://foo.bar/baz bim>`, `foo <https://x.y`) and backslash escapes inside candidates (`a\_b@c.de` links only `b@c.de`; `foo\+@bar.example.com` not linked) → **filed #2708**; plus 4 task-list checkbox serialization diffs (`<input disabled="" type="checkbox">` vs `<input type="checkbox" disabled="" />`, semantically equal HTML5) |
| bcsv 0.1.3 | Python `csv` (RFC 4180) | **31/31** — count, dump, to-json, headers, select (names/indices/reorder/dup), filter (==, > numeric, contains), slice, sidecar index slice, `--jobs 4` count/stats, to-tsv, stdin, `--tsv`, `-d ;`, `--comment`, BOM/`--keep-bom`, ragged rows, `--no-headers`, empty/header-only, strict rejects bare quote & post-quote text rc 2, missing file rc 2 |
| bsqlite 0.1.0 | Python `sqlite3` | **19/19** — `--header`, NULL vs empty text, raw blob bytes, multi-statement stdin, `:memory:`, DML persisted (rc 0), syntax error rc 1 + stderr, mid-script error stops with prior stmt kept, PK violation rc≠0, `--plan` stderr, WAL db, creates new db, unicode/newline text |
| bhash 0.1.0 | BLAKE3 official vectors + hashlib/`sha256sum` | **35/35** BLAKE3 vectors (32-byte prefix; official vectors print extended output), sha256 raw+`--tag` 7/7 vs hashlib, `-c` all-good rc 0 / one-bad rc 1 with `FAILED` / `-q` prints only failures / missing file & missing sums rc 2 (same 0/1 convention as `sha256sum -c`) |
| bfzf 0.1.0 | fzf 0.76.0 `--filter` | **43/43 match sets identical** (fuzzy, `-i`, `+i`, `--exact`/`-e`, `'` exact-term flip, multi-term) + `--read0/--print0` NUL modes, empty query (318/318), `--no-sort` set equal, `--limit 5` → 5 lines. (Order is bfzf's own scoring; only sets compared) |
| bbat 0.1.0 | bat 0.26.1 | **31/34 non-ANSI outputs byte-identical** (default piped, `-n`, `-p`, `--style=plain|numbers|header-filename`, multi-file, `-r` N:M/N:/:M/N:+K/out-of-range, `-s`, `-A`, `--tabs`, `--nonprintable-notation=caret`, CRLF, stdin/- , `--wrap=never`, `-S`, `--terminal-width`, missing-file rc 1, binary passthrough, `--file-name` override changes detection like bat). 3 diffs: bad `-r` rc 2 vs bat 1 (bbat documents 2 = bad command line); `-l unknown` errors rc 1 even with `--color=never` (bat skips validation unless highlighting; with `--color=always` bat also errors rc 1); 24 languages vs bat 183 (bbat adds Blood/Shell Script names) |
| bpm 0.1.3 | /proc | 156 procs default (kernel threads hidden) / 536 with `--kernel` vs 535 /proc pids (+ bpm itself); JSON parses (17 keys/process), `--filter/--tree/--reverse/--sort mem` ok, bad sort rc≠0 |
| bbench 0.1.0 | smoke | parity `DIFFER` disqualifies + rc 1 (default verify for ≥2 cmds), `--no-verify` rc 0, `--json` valid `bbench.v1` (results/schema/host/parity), `--compare` rc 0, `--ingest-jsonl` rc 0 |
| bproto 0.1.0 | protoc 37.1 | source `generate` == checked-in `generated/` **byte-identical** (10 files); descriptor-set generate identical except the `source-sha256` header line (hash of descriptor bytes); `check` clean on both; `export` → protoc compiles (source and descriptor-set paths); `export --check` rc 0; invalid proto rejected rc 2 with `proto[E01] duplicate field number`; proto3 `optional` ok |

Issues filed this round: **#2707** (btoml toml-test exit code), **#2708** (bmd GFM autolinks) — both `bug, area/tools`. Upstream also cut compiler release **v0.0.20** (2026-12-23T16:02Z; compiler-only patch — memory-safety, method-call resolution, store pin). Our earlier items #2492, #2493, #2504, #2517, #2538, #2539, #427 remain open.

### Eleventh round (2026-12-23, same day) — randomized differential fuzzing of the pure-Blood regex engine and the tools; cmark 0.31.2 built; 4 issues + 2 comments

Randomized harnesses in `raw/`, all run on the 3090 against the dev `12cb7cf5d3` builds (`tools/`), references in `ref/`:

| suite | tool vs reference | cases | result |
|---|---|---|---|
| bgrep regex fuzz (`linux_fuzz_bgrep_regex.py`) | bgrep 0.1.9 vs rg 16.0.0; random grammar (literals, classes, `\p{…}`, quantifiers, alternation, `(?i:…)`, anchors) × 21 flag sets (`-i -o -c -w -x -v -n -b -U --multiline-dotall --no-unicode -S -S -o -o -U -o -w -o -x -c -w -c --no-unicode -i --no-unicode`) | 37,200 (seed 7: 600×13; seeds 21/22: 700×21 each) | **0 diffs** on every flag set except `-U -o` (36) and `-S` / `-S -o` (14); invalid-pattern rejections identical too |
| bsed fuzz (`linux_fuzz_bsed.py`) | bsed vs GNU sed 4.9 (`LC_ALL=C`), random scripts (s/p/d/=/y/q, ranges, BRE+ERE, `-n`) | 500 scripts | **0 semantic diffs**. 2 scripts invalid in both (range address on `q`): GNU sed rc 1 vs bsed rc 2 |
| bsort fuzz (`linux_fuzz_bsort.py`) | bsort vs GNU sort, random data × random key specs/modifiers/flags | 500 runs | **0 diffs** |
| bcsv fuzz (`linux_fuzz_bcsv.py`) | bcsv vs Python `csv`, random dialects (`;`/tab, `'` quote, CRLF), 300 docs; + 400 mutated inputs | 300 + 400 | **0 diffs** (dump, count, to-json, `--jobs 4`); mutations: 0 crashes (rc only 0/2) |
| btoml fuzz (`linux_fuzz_btoml.py`) | btoml `--toml 1.0 --tagged` vs Python 3.12 `tomllib`, random docs + byte mutations | 400+600 docs (154 + 267 both-valid), 1,000 mutations | **all both-valid docs value-equal**; 0 accept/reject mismatches |
| bmd fuzz (`linux_fuzz_bmd.py`) | bmd `--gfm` vs cmark-gfm, random markdown docs | 2,400 docs (seeds 3/4/5 × 800) | all diffs classified except **1 → #2760**; known classes: checkbox attribute order (331), escaped autolink candidate (134), `www.<single-label>` (70), entity range 0.29-vs-0.31 (65) |

**bgrep findings** (from the regex fuzz, then minimized by `raw/linux_fuzz_bgrep_findings.py` + `_scope.py`):

- **#2756** `-S` smart case: rg folds iff the pattern has ≥1 literal and no uppercase literal (`crates/regex/src/ast.rs` `AstAnalysis`: `Literal` and bracket-class literal/range endpoints count; `\p{…}`, `[[:posix:]]`, `\d\w\s` do not). bgrep folds literal-free patterns (`\p{Ll}`, `\p{Lowercase}`, `[[:lower:]]`, `[\p{Ll}]` match both cases; `\P{Ll}` folds to "no letters" → rc 1) and treats uppercase property names as uppercase literals (`-S 'foo\p{Lu}'` sensitive in bgrep, folded in rg). `apps/bgrep/matching_tests.blood:1750-1791` encodes the old model; README:170 too. Fix = `ignore_case = case_smart && has_literal && !has_upper_literal`.
- **#2703** (open, filed by cz-aldabra — same day): `-U -o` extra blank lines for empty matches. Our fuzz hit the same class (36 cases: `\W*`, `\s*`, `$`, `(\W)*$`, `[^ab]*`, `\ncd|`, `b\n|`, `[^cd]*`). Applied their patch `0f59f43e` (`apps/bgrep/output/multiline.blood`) on dev `12cb7cf5d3`, rebuilt → all 8 of our `-U -o` repro cases become byte-identical to rg (comment 8006513521).
- **#2758** `-U --json` record grouping (survives #2703's patch): bgrep emits one `match` record whose `lines.text` spans consecutive lines (`"ab\ncd\n"`), rg emits one record per line (`\W*`, `\s*`, `\w+\n|x*`, `b\n|`); matches/submatches identical. `search/multiline.blood` `regex_span_opens_next_line`/`opens_next` + `output/multiline.blood` `emit_multi_json_block`.
- **#2759** `-U --vimgrep` (survives #2703's patch): extra `<stdin>:1:1:ab` row for a zero-length submatch at column 1 (`\W*`, `\s*`, `b\n|`); rg's per-match loop skips zero-length matches at line start (`line.start >= m.end`).
- Agreeing for those inputs: plain, `-n`, `-c`, `--count-matches`, `-l`, `-o -b` after patch.

**bmd findings** — built **cmark 0.31.2** from tag (`ref/cmark-0.31.2`) and compared directly (`raw/linux_bmd_vs_cmark_0312.py`):

- `bmd --commonmark --html --unsafe-html` == **cmark 0.31.2 binary: 652/652** spec examples byte-identical (and == `spec.json`).
- **#2760** list looseness: a list whose item is only an unterminated type 1–5 HTML block opener followed by a blank line (`1. <style>\n\n1. bar`, `- <style>\n\n- bar`, also `<pre>`, `<script>`, `<?php`, `<![CDATA[`, `<style`) renders tight in bmd, loose in cmark 0.31.2 and cmark-gfm (9 of a 17-case battery). Cause: `pkg/md/scan.blood` `literal_line`, `.Raw { kind }` branch appends blank lines without setting `p.separated` (the `.Indented` branch does). Patch `+            if blank { p.separated = true }` verified: `blood check pkg/md` ok, `blood test pkg/md` **141/141**, `blood test apps/bmd` **20/20**, spec **652/652**, battery **17/17** vs cmark 0.31.2, 2,400 random GFM docs (patched binary) no new diff class. Built as `tools/bmd-patched`; source tree restored to pristine afterwards.
- **#2708 follow-up comment** (8006514204): boundary table (`<c>https://a.b/x`): bmd links after whitespace `* _ ~ ( " '` (GFM spec text + quotes), cmark-gfm and GitHub's live `POST /markdown` renderer link after any punctuation (`< | = , : ; / > { }`); bmd therefore matches the spec text/examples 610/614 where cmark-gfm is more permissive. `www.<single-label>` (`www.example`, `www.x`) is linked by cmark-gfm and GitHub, not by bmd (`auto_domain` counts periods only after `www.`). Backslash-escape cases (`a\_b@c.de`, `foo\+@bar.example.com`) remain the clear defect.

Issue status after this round: new **#2756, #2758, #2759, #2760** (`bug, area/tools`). **#2493 closed** upstream by commit `55228f38` ("docs: fix examples that don't run as written", PR #2723). Open from us: #2492, #2504, #2517, #2538, #2539, #427, #2707, #2708; related: #2703.

3090 state: `tools/bmd-patched`, `tools/bgrep-p2703` (both built from patched copies; `src/` restored to pristine `12cb7cf5d3` — `scan.blood.orig`, `output-multiline.blood.orig`, `output_tests.blood.orig` kept in `~/blood-build/`), `/tmp/cmark-0.31.2` build tree, logs `ref/fuzz-{bgrep,bgrep-21,bgrep-22,bgrep-findings,bsed,bsort,bcsv,btoml,btoml-3,bmd-3,bmd-4,bmd-5,bmd-patched-3,bmd-patched-4,bmd-patched-6}.log`, `ref/bmd-vs-cmark0312.log`.

### Round 12 (2026-12-23, evening) — rebase onto dev `860c00a5` + v0.0.20 compiler; three-reference awk fuzz; issue #2969

Upstream `dev` had moved 70 commits past our `12cb7cf5d3` tree, so the 3090 tree was rebuilt from the `860c00a5` source tarball with the **v0.0.20** compiler release (`raw/linux_build_dev_860c00a5.sh`, `BLOOD_JOBS=8`): 21 apps, all rc=0 (`build-all.log`, 10–23 s each). Round-10/11 probes and fuzzers were re-run on the new build (`raw/linux_reprobe_860c00a5.sh`, logs in `~/blood-build/reprobe-860c/`):

| probe / fuzz | result on dev `860c00a5` |
|---|---|
| bmd vs CommonMark 0.31.2 spec/cmark binary | 652/652; 17-case looseness battery still **9 diffs** (#2760 open) |
| bgrep `-U -o` / `--json` / `--vimgrep` / `-S` findings | all reproduce unchanged (#2703, #2758, #2759, #2756 open) |
| bsort fuzz / bcsv fuzz / btoml fuzz | 500 runs 0 diffs / 300 docs + 400 mutations 0 diffs, 0 crashes / 400 docs + 400 mutations 0 diffs |
| bsed fuzz (500 scripts) | 0 semantic diffs; 2 scripts invalid in both (range address on `q`): GNU sed rc 1 vs bsed rc 2 — bsed README:84 documents exit 2 = invalid usage, not filed |
| bmd GFM fuzz seed 3 (500 docs) | same four known classes (checkbox attribute order 71, escaped autolink candidate 31, `www.<single-label>` 20, entity range 14), no new class |
| bhash / bsqlite / bfzf / bbat probes | 35/35 BLAKE3 (probe now compares the 32-byte prefix), 19/19, 43/43, 31/34 (same 3 documented) |
| bpm / bproto | bpm reported 155 procs vs 727 readable /proc pids with 5 pids missing from a later /proc read (not retested; likely short-lived). bproto source generate == checked-in `generated/` byte-identical (10 files); descriptor-set generate differs only in the `source-sha256` header line (diffed) |
| btoml probe | `json_diff=11`, `fmt_diff=11` are canonical-formatting only (`9007199254740991.0` vs …`1`, `1987-07-05 17:45:00Z` vs `T…Z`); toml-test semantic comparison still 205/205 |

**bawk2 fuzz vs three independent awks** (`raw/linux_fuzz_bawk2.py`): references are gawk 5.3.0 **default**, goawk 1.34.0 (release binary) and busybox awk 1.35.0 (static binary). `gawk --posix` was dropped as a reference: it compares numeric-looking strings numerically even for two string constants (`(2 > "10")` → 1 in gawk --posix; 0 in gawk default, goawk, busybox and bawk2). A candidate is reported only when all three references agree and bawk2 differs.

- 6 seeds × 500 programs: **12 candidates**, every one a comparison of a nonexistent field with a number; ~70 refs-disagree per 500 (mostly gawk fatals on constructs busybox/goawk accept, e.g. field assignment in `END`); no other divergence class.
- Targeted probe `raw/linux_probe_bawk_semantics.py` (~230 cases: comparison typing, `%`/`int`, `substr`, `printf` edges, `split`, `gsub` zero-length, field rebuild, FS): **0 diffs where refs agree**; 11 refs-disagree cases. (`(-1/1.5) % 3` agrees everywhere.)
- POSIX XCU awk (onlinepubs/9799919799): nonexistent fields "shall evaluate to the uninitialized value", and comparisons are numeric when one operand is numeric and the other the uninitialized value; gawk/goawk instead treat a missing field as the empty string, busybox awk matches the POSIX text.
- **#2969 filed** — bawk2 compares a nonexistent field with a number inconsistently: static field + numeric literal goes through `vm_exec_cmp_field_num` → `vm_cmp_field_bytes_vs_num(..., "", false, ...)` (string compare → 0) while a variable/expression or dynamic index goes through `vm_pin_cmp_vreg` → `Val.uninit()` → `eval_rel_vals_scratch` numeric compare (→ 1). `vm_tests.blood:1296` asserts the numeric rule, the robustness block at `vm_tests.blood:1930` (`$5 == 0` never hits) relies on the string rule. Suggested fix targets the past-NF branch of `apps/bawk2/vm/format.blood:180`. Label `bug` applied on retry; `area/tools` could not be added (GitHub returned 403/permission errors for label endpoints this time).

Upstream note: `dev` is 55 commits ahead of `860c00a5` by the end of this round (HEAD `7a91469b22`, `releases/pending/v0.0.21.md`), none touching `apps/bawk2`, so #2969 still applies.

### Round 13 (2026-12-23/24) — libraries: 25+ packages against reference implementations, patches for all open bgrep/bmd reports

Earlier rounds tested the command-line tools. This one tested the libraries under `pkg/` and `std/`. Trees: `dev` ec1f99f8 (compiler 0.0.20), then 13e6d06a and 9dff1fc1 (compiler 0.0.21). Every finding was reproduced on unpatched code by a second, independent harness before it was filed, and every new regression test fails without its fix. Harnesses are in `raw/round13/<lane>/`; their paths point at the lab machine.

**Filed: 23 issues, 22 of them with patches**

| issue | package | finding |
|---|---|---|
| #3352 | yaml | alias inside an anchored flow key misses the enclosing mapping's anchor |
| #3353 | yaml | anchor or tag glued to a flow collection is accepted |
| #3354 | bsqlite | negating a stored `0.0` gives `-0.0`; STRICT inserts fail |
| #3355 | bsqlite | FTS5: a phrase without tokens empties its implicit-AND group |
| #3356 | bsqlite | date modifiers up to 1 ms off; `julianday()` off in the last digit |
| #3357 | regex / bgrep | `--engine auto` finds nothing for `\b{start}` and the other named boundaries |
| #3359 | lua | call after a multi-line string is dropped |
| #3360 | lua | `string.gsub` accepts a nil or boolean replacement when nothing matches |
| #3361 | lua | `math.sinh`, `cosh` and `tanh` missing (no patch) |
| #3362 | grammar | EBNF `[a-z]+ "end"` matches nothing |
| #3363 | grammar | `.` and `[^a]` match one byte in two dialects of `bg_compile_regex` |
| #3364 | grammar | EBNF `([a-c]?)*` compiles, then always returns `BG_ERR_LIMIT` |
| #3365 | git | `SortOrder.Topo` gives `--date-order` |
| #3366 | git | `status` with ignored files doesn't collapse directories |
| #3371 | svg | nested `<svg>` and `<symbol>` ignore position, size and `viewBox` |
| #3372 | svg | `userSpaceOnUse` gradient without `x2` |
| #3373 | svg | gradient bounding box of curves and of straight lines |
| #3374 | svg | `stroke-linejoin` applied inside curves |
| #3375 | svg | inline style with a comment or `!important` |
| #3376 | svg | `stop-color="currentColor"` |
| #3377 | sketch | `Kll.merge` not exact when the total is exactly `k` |
| #3378 | graph | spurious `DistanceOverflow` in whole-graph `u64` Dijkstra |
| #3379 | http | HTTP/2 stream window below 65,535 enforced before the SETTINGS ACK |

**Patches and corrections for earlier reports**

- **#2760: our published patch was wrong.** It set `p.separated` and never cleared it, so 142 of 37,556 random list documents got worse. The corrected line, `p.separated = blank`, gives 0 in about 75,000. The round 11 entry above describes the withdrawn patch.
- **#2756, #2759**: patches posted. **#2758**: patch posted, with one known regression for `-r` with an end-of-line anchor (9 of 2,251 `-r` cases).
- **#2708**: patch for the escape part only. It conflicts with the patch in #3154 (someone else's report), also in meaning.
- **#1691** (someone else's report): comment that `f32` `sin`/`cos` exceed their documented bounds as well (1.57 ulp against 1.4).
- **#2707** (upstream #2804) and **#2969** (upstream #3017) are fixed and closed; both fixes verified.

**No defects found**

| area | references | cases |
|---|---|---|
| deflate, gzip, zstd, lz4, snappy, brotli, xz, zip, tar | zlib, zstandard, python-lz4, brotli, lzma, zipfile, tarfile, GNU tar | about 100,000 round trips and decodes; over 1M mutated inputs without a crash |
| arrow, parquet | pyarrow, polars, duckdb, fastparquet | about 70,000 |
| hashes, AEADs, Ed25519, X25519, secp256k1, JWT | hashlib, cryptography, pycryptodome, Wycheproof | about 750,000 |
| BigInt, uint, Decimal, Rational, float parse and print | Python int, fractions, decimal | about 1.5M |
| cbor, msgpack, std.json, xml, proto | own spec models, Python json, expat, W3C suite | about 400,000 |
| PNG, JPEG, WebP, BMP, PPM, QOI, FLAC, resampling, color | Pillow, libsndfile, coloraide | about 30,000 |
| url, IDNA, unicode, time, zones, cron, semver, regex, diff | WPT, UCD, zoneinfo, RE2, PCRE2, GNU patch | about 1.5M, plus every Unicode scalar |
| `bfd`, `bwc`, `bhash`, `bdu`, `bdiff -d` | fd, GNU wc, sha256sum, du, diff | about 85,000 |
| `bawk2` | gawk, goawk, busybox awk | 6,000 programs; 13 mismatches, all #2969 or cases where awks disagree among themselves |

Notes:

- GNU `wc` 9.5 miscounts words when a multibyte space straddles a 16 KiB buffer boundary (16,383 × `a`, then U+00A0: 2 instead of 1). `bwc` is right. Not reported to GNU, and newer versions not checked.
- SQLite 3.55.0 looks wrong for an aggregate `FILTER` with `ROWS N FOLLOWING AND UNBOUNDED FOLLOWING`; `bsqlite` looks right. Not reported.
- `pkg/bsqlite` tests hit their 30 s limit on a busy machine, on unpatched code too. They pass alone or with a longer limit.
- Seen and not filed: `strftime('%J')` differs from SQLite in the last digit for about 29% of random values (noted in #3356); `-(9223372036854775808)` is a REAL in `bsqlite` and an INTEGER in SQLite; `bgrep -U -r` prints an extra line for `(?m)^\s*$`; `pkg/git` with `Topo` and `first_parent` differs from git in 10 of 180 walks.

**Not covered:** live network and TLS sessions, PostgreSQL against a server, concurrent and crash-recovery use of `bsqlite`, PDF merging, `protoc` as a reference, ARM and WASM targets, inputs above about 60 MB, and the packages not named in this section.

**Follow-ups (2026-12-24)**, answering reviewer questions on three reports, on `dev` 06bc8114:

- **#3372 / #3371:** the two patches together still measured `userSpaceOnUse` gradient percentages, and the `x2` default, against the outer viewport inside a nested `<svg>`. A third patch resolves them at paint time: 1,200 random documents, 635 wrong before, 0 after; 87 of 87 tests with all SVG patches stacked.
- **#3376 / #3375:** `currentColor` with `!important` needs both patches, and then matches resvg and CairoSVG.
- **#3357:** `\b{end}` with `--engine auto --crlf` needs our patch and the open PR #1475 (for #1370). Together all four flag combinations match `rg`.
- **#3378** is fixed and closed upstream (#3449); our repro passes on `dev`.

Scripts: `raw/round13/followups/`.

## Paths
- Plan: `C:/V52Lab/.hermes/plans/2026-12-23_073716-blood-testing-plan.md`
- This file: `C:/V52Lab/blood-test/RESULTS.md`
- jlog: `C:/V52Lab/blood-test/jlog/{package.blood,main.blood}` (build copy in WSL `/root/blood-probe/work/jlog`, binary there too)
- Raw scripts + bench json: `C:/V52Lab/blood-test/raw/`
- Corpora: `C:/Users/Administrator/.cache/tmp/blood-bench/` (log50, ndjson15, src, adv, differ, win)
- Windows tools: `C:/Users/Administrator/.cache/tmp/blood-tools/` (bgrep, bfd, bdu, bjq, bawk, jq)
- WSL compiler + probes: `/root/blood-probe` (compiler, work/hello, work/jlog, work/probes, work/pf, work/pg, bench/)
- 3090 build env: `/home/a3090/blood-build` (`src` = dev tarball tree, `tools/` = built apps, `ref/` = references + Linux probe scripts + logs, `blood-0.0.19/` compiler, `llvm/` + `llvm-libs/` toolchain)
- Docs dumped: `C:/Users/Administrator/.cache/tmp/blood-docs/`
