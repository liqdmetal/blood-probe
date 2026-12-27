# Round 43 — never-probed Blood apps on 0.0.25

Blood 0.0.25 (store vintage #e480e909), run from the workspace root
/tmp/blood-src-0.0.25 in WSL Ubuntu-24.04 with /tmp/blood-0.0.25/blood.
All three apps carry *_tests.blood files; none has a test section in its
package.blood. Each was run as `blood test apps/<name>` and the verdict
line below is quoted verbatim from that run's output. The probe repo
C:/V52Lab/blood-test was not edited or committed.

## bterm — pass (149/149)

What it is: a standalone interactive terminal application (namespace
bterm, entry bterm.main) hosting pkg/ui/terminal in native pkg/ui
windows — multi-window, multi-tab, split panes, TOML config with hot
reload, 42 built-in themes, Kitty graphics and OSC notifications
(bterm/README.md).

How it is tested: nine *_tests.blood files in apps/bterm (args,
chrome, cli_cmds, config, config_io, inspector, keymap, layout, main,
themes tests); its package.blood defines a "tests" batch including
apps/bterm/*_tests.blood. No display was needed — the tests are
headless unit tests over the app logic.

Exact command (run twice, identical result):

    cd /tmp/blood-src-0.0.25 && timeout 600 /tmp/blood-0.0.25/blood test apps/bterm

Result: exit code 0, verdict line

    ok listed=0 picked=149 executed=149 passed=149 failed=0 skipped=0 refused=0

with the note "test verdict cache disabled for apps/bterm: native link
inputs could not be proved". Tests: 149 picked, 149 passed, 0 failed,
0 skipped.

## blood-sd — pass (61/61)

What it is: a find-and-replace CLI with sd ergonomics over stdin or
files, using std.bytes.find SIMD search, pkg/regex, and atomic
temp-file rename (blood-sd/README.md).

How it is tested: seven *_tests.blood files in apps/blood-sd (class,
cli_path_fidelity, literal, pivot, preview, regex, sd, stream tests);
package.blood declares no test section, so the workspace runner picks
the *_tests.blood files up from the app directory.

Exact command:

    cd /tmp/blood-src-0.0.25 && timeout 300 /tmp/blood-0.0.25/blood test apps/blood-sd

Result: exit code 0, verdict line

    ok listed=0 picked=61 executed=61 passed=61 failed=0 skipped=0 refused=0

Tests: 61 picked, 61 passed, 0 failed, 0 skipped.

## blood-loc — pass (45/45)

What it is: a code line counter in the style of tokei/scc, built over
pkg/walk with allow_ffi: true and a quiet EPIPE exit 0
(blood-loc/README.md).

How it is tested: apps/blood-loc/loc_tests.blood (the app's only
*_tests.blood file); package.blood declares no test section, so the
test file was run directly.

Exact command:

    cd /tmp/blood-src-0.0.25 && timeout 120 /tmp/blood-0.0.25/blood test apps/blood-loc/loc_tests.blood

Result: exit code 0, verdict line

    ok listed=0 picked=45 executed=45 passed=45 failed=0 skipped=0 refused=0

Tests: 45 picked, 45 passed, 0 failed, 0 skipped.

## Summary

- bterm: pass — 149/149, exit 0
- blood-sd: pass — 61/61, exit 0
- blood-loc: pass — 45/45, exit 0
- Total: 255 tests picked, 255 passed, 0 failed, 0 skipped.
- No app needed a display, TTY, network or GPU; none was blocked.
- All numbers above are read from the apps' own `blood test` output.
