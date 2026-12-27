# blood-scanner trial — 2026-12-27

Blood 0.0.25 (store vintage #e480e909), compiler /tmp/blood-0.0.25/blood.
Cloned fresh into /tmp/blood-scanner; nothing edited in C:/V52Lab/blood-test.

## 1. Repo

- URL: https://github.com/hashgraph-online/blood-scanner
- Commit: 2101f9558416a3fde13382c2c1dcf03b35520827 (2026-12-27 21:06:16 UTC, github-actions[bot])
- Licence: Apache-2.0 — file `LICENSE` at the repo root; `gh api` reports spdx_id Apache-2.0.
- Version: 0.11.0 (package.blood). Stars 52, pushed 2026-12-27T21:06:18Z.
- What it is: static security scanner and trust scoring for Blood projects, as a library plus a `blood-scanner` CLI. The root package declares caps [.Fs] only — "Reads files under one folder. Never builds, runs or downloads the project it scans." (package.blood).

## 2. Build

- Exact command (from its README, "Build it yourself", which pins Blood 0.0.25):

      cd /tmp/blood-scanner && /tmp/blood-0.0.25/blood pkg fetch
      cd /tmp/blood-scanner && /tmp/blood-0.0.25/blood build blood_scanner_cli.main --release -o ./blood-scanner

- Result: built. `pkg fetch` -> "pkg: 3 verified dependencies", exit 0.
  `blood build` -> "ok: built blood_scanner_cli.main -> ./blood-scanner", exit 0,
  binary 2,712,808 bytes. `./blood-scanner -V` -> 0.11.0.
- Own tests: `cd /tmp/blood-scanner && /tmp/blood-0.0.25/blood test` -> exit 0,
  "ok listed=0 picked=259 executed=259 passed=259 failed=0 skipped=0 refused=0".
- No token, network service or credential needed. The `online` command (git/gh) was not used.

## 3. On jlog (our 141-line CLI)

jlog found at /mnt/c/V52Lab/blood-test/jlog (main.blood 141 lines, package.blood 5 lines; identical copy in /root/blood-probe/work/jlog). Used the probe-repo copy.

- Scanner: `cd /tmp/blood-scanner && ./blood-scanner scan --format json --output /tmp/jlog-scan.json /mnt/c/V52Lab/blood-test/jlog` -> exit 0, score 77 (C), gate clear, confidence high. Coverage: filesSeen 2, filesChecked 2, 100%.
  - Findings: 5 (2 medium, 3 low), all in the JSON `evidence` array:
    1. medium BLOOD_STORE_NOT_IGNORED .gitignore (no line) — "No `.gitignore` entry for `.blood/`."
    2. medium TOOLCHAIN_UNPINNED package.blood (no line) — "No `toolchain` is set."
    3. low LICENSE_MISSING LICENSE (no line) — "No licence file in the project folder."
    4. low README_MISSING README.md (no line) — "No README in the project folder."
    5. low SECURITY_MD_MISSING SECURITY.md (no line) — "No SECURITY.md in the project, `.github` or `docs` folder."
  - Only 1 of the 5 touches code-adjacent config (package.blood); the rest are project-hygiene checks. Zero findings inside main.blood.
- `blood lint` on the same jlog: `cd /tmp/blood-src-0.0.25 && /tmp/blood-0.0.25/blood lint /mnt/c/V52Lab/blood-test/jlog` -> exit 0, 0 bytes of output (also `--json` -> exit 0, 0 bytes). So blood lint = 0 findings, as in RESULTS.md.
- Verdict on jlog: both clean on code; the scanner adds project-level nits, not code findings.

## 4. On the on-disk apps/ tree

Apps tree: /tmp/blood-src-0.0.25/apps — 594 files on disk, 535 of them *.blood (counted with find this turn).

- Scanner: `cd /tmp/blood-scanner && ./blood-scanner scan --format json --output /tmp/apps-scan.json /tmp/blood-src-0.0.25/apps` -> exit 0, score 61 (D), gate clear, confidence high. Coverage: filesSeen 594, filesChecked 593, filesSkipped 1, 99% (gap: binary file bterm/assets/AppIcon.icon/Assets/terminal-drop.png).
  - Findings: 1,937 (929 medium, 1,008 low, 0 critical, 0 high, 0 info). 1,910 carry a file:line.
  - By rule: LIBC_BYPASS 1,547; UNAUDITED_CRYPTO_USE 144; PROCESS_EXEC 108; SHELL_WRAPPER 82; TOOLCHAIN_UNPINNED 24; FFI_SELF 17; FFI_DEP 11; BLOOD_STORE_NOT_IGNORED 1.
  - Samples (file:line, as reported):
    1. medium UNAUDITED_CRYPTO_USE bawk2/array.blood:69 — "Uses `std.crypto`."
    2. medium UNAUDITED_CRYPTO_USE bawk2/array.blood:92 — "Uses `std.crypto`."
    3. medium UNAUDITED_CRYPTO_USE bawk2/array.blood:413 — "Uses `std.crypto`."
    4. medium UNAUDITED_CRYPTO_USE bawk2/array.blood:456 — "Uses `std.crypto`."
    5. medium UNAUDITED_CRYPTO_USE bawk2/array.blood:497 — "Uses `std.crypto`."
  - 1,547 of 1,937 (80%) are a single rule, LIBC_BYPASS — this is a security/FFI-annotation view of the tree, not style.
- `blood lint` on the same tree: `cd /tmp/blood-src-0.0.25 && /tmp/blood-0.0.25/blood lint apps` -> exit 0, 1,399 lines total: 47 warnings + 1,352 advice = 1,399 findings, spread over 168 files. Top rules: needless_clone 906, banned_knob_name 273, unwired_export 34, unmarked_copy 32, manual_for_else 32, large_copy_struct 28.
  - Samples: apps/bawk2/array.blood:988:1 warning lint[unwired_export]; apps/bawk2/fmt.blood:66:1 warning lint[unwired_export]; apps/bterm/transport.blood:560:88 warning lint[silent_catch].
- Comparable view: scanner 1,937 vs blood lint 1,399 — same order of magnitude, but the two count different things (security/FFI annotations vs style/ownership lint). Neither subsumes the other; blood lint's 47 warnings are the only "fail-worthy" ones (its exit code is 0 because advice-only, warnings present but no --strict analogue).

## 5. Verdict: watch

Integrate later, watch for now. The scanner builds cleanly on 0.0.25, is 259/259 in its own tests, needs no network, and its JSON is well-formed — but on our code it fires 0 findings inside main.blood and 1,937 on apps/ dominated by one FFI rule, while `blood lint` gives the denser code-level signal (1,399, incl. 47 warnings). It is a complement, not a replacement. Re-trial after it settles its LIBC_BYPASS density; if it keeps the 80%-one-rule shape, treat its score as a security/FFI signal only.
