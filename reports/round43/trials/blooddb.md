# BloodDB trial — 2026-12-27

Bot: 3090. Model: muse-glimmer-1.5-30b-uncensored.
Trial of 0xkernveil/BloodDB as a store for probe history (JSON/JSONL under
C:/V52Lab/blood-test/reports/, round32..round43, coverage.md, matrix.json).
No push. Nothing edited or committed under C:/V52Lab/blood-test.

## 1. Clone

Command (WSL Ubuntu-24.04):

    rm -rf /tmp/blooddb
    git clone https://github.com/0xkernveil/BloodDB /tmp/blooddb

Output:

    Cloning into '/tmp/blooddb'...
    remote: Total 1324 (delta 837), reused 1150 (delta 673), pack-reused 0
    Receiving objects: 100% (1324/1324), 1.80 MiB
    Resolving deltas: 100% (837/837), done.

Recorded:

    $ git rev-parse HEAD
    809feab239cf4e5713c80909504f40f3a844f316
    $ git log -1 --format="%H %s %ci"
    809feab239cf4e5713c80909504f40f3a844f316 chore(release): finalize BloodDB v0.7. CHANGELOG 2026-12-27 13:58:49 +0300
    Licence: MIT — LICENSE file first line "MIT License", copyright 2026 0xkernveil; README badge: "license-MIT".

Compiler used (given context, verified this turn):

    $ sha256sum /tmp/blood-0.0.25/blood
    1b4f8035447afe307ce1c48239579948ddab8b0014e09f44661e7eafd63192de
    $ /tmp/blood-0.0.25/blood --help
    usage: blood [options] <verb> [args] ... build ... test ...

README build path is `make bootstrap` (pins Blood 0.0.23, commit
f3fc22cb0beab5bef698feaf274a7d472deb61af) then `make build`. I used the
given 0.0.25 compiler instead of downloading 0.0.23, via `make build
BLOOD=/tmp/blood-0.0.25/blood` (Makefile build target runs
`sh scripts/build-native.sh "$(BLOOD)" blooddb`).

Scratch copy also at D:/chef/scratch/blooddb (git status clean, STATUS_RC=0).

## 2. Build

Command:

    cd /tmp/blooddb && make build BLOOD=/tmp/blood-0.0.25/blood

Output:

    sh scripts/build-native.sh "/tmp/blood-0.0.25/blood" blooddb
    ok: built blooddb.main -> ./build/compile.hRdUAo/blooddb
    real 0m8.974s  user 0m20.660s  sys 0m4.713s

Result: PASS. `build/blooddb` exists, 1,270,136 bytes, executable.
No service needed: single-file embedded `.bdb`, zero daemons (README).

## 3. Tests

Command:

    cd /tmp/blooddb && make test BLOOD=/tmp/blood-0.0.25/blood

Output (verbatim counts lines):

    ok: check
    ok: 0 lint findings
    ok: built blooddb.main -> ./build/compile.7qwcQ3/blooddb
    ok listed=0 picked=31 executed=31 passed=31 failed=0 skipped=0 refused=0
    Ran 150 tests in 59.930s
    FAILED (failures=1, skipped=17)
    [PASS] lifecycle_history_and_restore (12 steps)
    [PASS] tombstone_delete_and_revival (13 steps)
    [PASS] import_reimport_and_validation_errors (10 steps)
    make: *** [Makefile:20: test] Error 1

The one Python failure:

    FAIL: test_non_contention_io_errors_are_not_retried (test_lock_timeout.LockTimeoutTests...)
    AssertionError: 0 != 1 : (('--lock-timeout-ms', '1000', 'put', PosixPath('/tmp/mpfxoy5_tg/denied.bdb')), b'', b'{"id":"k","rev":1,"op":"put"}\n')

Status: FAIL (make Error 1). Blood native tests 31/31 passed; Python
discovery 150 ran, 1 failure, 17 skipped. The differential conformance
loop (3 seeds x 1000 steps) did not run — make stopped at the Python
discovery failure. I did not invent a count for it.

## 4. Smoke (create + write + read + commit + second connection)

Commands (absolute path, in /tmp, fresh file):

    rm -f smoke.bdb
    /tmp/blooddb/build/blooddb init smoke.bdb
    /tmp/blooddb/build/blooddb put smoke.bdb probe-round43 '{"round":43,"verdict":"pass"}'
    /tmp/blooddb/build/blooddb get smoke.bdb probe-round43
    /tmp/blooddb/build/blooddb verify smoke.bdb
    /tmp/blooddb/build/blooddb get smoke.bdb probe-round43   # second, separate process
    /tmp/blooddb/build/blooddb history smoke.bdb probe-round43

Output:

    {"latest_rev":0}          INIT_RC=0
    -rw------- 1 root root 12288 ... smoke.bdb
    {"id":"probe-round43","rev":1,"op":"put"}   PUT_RC=0
    {"id":"probe-round43","rev":1,"doc":{"round":43,"verdict":"pass"}}  GET_RC=0
    {"ok":true,"format":2,"latest_rev":1,"transactions":1,"pages":0,"bytes":12822}  VERIFY_RC=0
    {"id":"probe-round43","rev":1,"doc":{"round":43,"verdict":"pass"}}  SECOND_RC=0
    {"id":"probe-round43","revisions":[{"rev":1,"op":"put","doc":{"round":43,"verdict":"pass"}}]}  HIST_RC=0

Each `put` is a transaction (rev 1, transactions 1 in verify); no
separate commit command exists in the CLI. A second, separate process
sees the row. Smoke: PASS.

Fit check: probe history is JSON/JSONL files today; BloodDB stores one
JSON doc per key with built-in history/restore/branching — a plausible
fit, but no key schema, no migration of round33..round43, and the
Python test failure above is uninvestigated. Verdict: watch.

## 5. Verdict: watch

Builds and smoke-tests cleanly with Blood 0.0.25 in ~9 s, but
`make test` fails (1 of 150 Python tests) and no probe-history
migration was done. Not integrate until the lock-timeout failure is
explained and one round is imported.


---

## Correction, same day — the one Python failure was a root artifact

The single Python failure was `tests/test_lock_timeout.py:94`, which does
`denied.chmod(0)` and then expects `put` to fail with `ERR_IO`. The suite was
run as **uid 0** inside WSL, and root bypasses file permission bits, so the
write succeeded (rc 0) and the assertion read `0 != 1`.

Proof: the same test as an unprivileged user passes —

    su -s /bin/bash nobody -c "cd /tmp/blooddb && HOME=/tmp python3 -m unittest       tests.test_lock_timeout.LockTimeoutTests.test_non_contention_io_errors_are_not_retried -v"
    test_non_contention_io_errors_are_not_retried ... ok

Re-run as `nobody`, the two arms that make stopped at:

| Arm | Result |
|---|---|
| Blood native (`blood test --engine native`) | 31/31 pass |
| Python discovery (`unittest discover -s tests`) | 150 ran, **0 failed**, 17 skipped |
| Differential conformance, seed 13 / 1000 steps | PASS |
| Differential conformance, seed 42 / 1000 steps | PASS |
| Differential conformance, seed 129 / 1000 steps | PASS |

No code changed. Verdict revised from **watch** to **integrate-candidate**:
builds in 8.97 s on 0.0.25, smoke passes end to end (init, put rev 1, get,
verify ok, a second process sees the row), native 31/31, Python 150/150, and
three 1000-step differential seeds against the reference oracle.
