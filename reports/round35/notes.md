# Blood Browser source compatibility

[Five packages](README.md) from [Blood Browser](https://github.com/context-dot-dev/blood-browser/tree/7de0bf2d81da4c5505af7010505c4ca4ab850599)
passed 316 tests per compiler on Linux x86-64. The original workspace pins
Blood 0.0.21. We tested package source against 0.0.23 and 0.0.24 in fresh
workspaces with their bundled libraries. This leaves the full application,
locked workspace build and runtime behavior outside this comparison.
The [offline MCP exercise](../../raw/round30/README.md) covers a released binary.

## Reproduce

Use trusted local Git repositories containing the commits below, Linux,
Python 3.9+ and two unpacked Blood releases. Tests run native code. From
the probe root, adjust paths to match your checkouts.

```bash
set -eo pipefail
browser=../blood-browser
blood=../blood
rev=7de0bf2d81da4c5505af7010505c4ca4ab850599
xml=37743b769c9addf5c6ed0357caede6d6e8979992
src=$(mktemp -d)
git -C "$browser" archive "$rev" package.lock pkg/base pkg/dom pkg/unorm pkg/html pkg/css | tar -x -C "$src"
git -C "$blood" archive "$xml" pkg/xml | tar -x -C "$src"
python3 raw/matrix.py "$src" ../blood-0.0.23/blood ../blood-0.0.24/blood \
  --project blood-browser --revision "$rev" --out browser-results
```

Use a fresh output directory. Add `--package css` to focus on CSS.
The source revision is caller supplied. The runner checks the XML commit
in the browser lockfile and the XML tree digest against the pinned archive.
The digest is SHA-256 over sorted relative UTF-8 filenames, each followed
by a zero byte and the raw SHA-256 digest of that file.

## Why CSS needs HTML

Staging only the CSS manifest dependencies exposed unresolved `html.parse`
calls in `effects_tests.blood` and `selector_tests.blood` on both releases.
The browser workspace already contains HTML. The isolated CSS fixture
includes it too. HTML requires XML, so the runner changes the temporary
HTML manifest from an external XML dependency to a local one using the
pinned files. Original source and test bodies stay unchanged. No dependency
fetch or project install is needed during the run.
