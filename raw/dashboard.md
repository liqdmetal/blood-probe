# Dashboard and release checks

[Explore the public dashboard](https://liqdmetal.github.io/blood-probe/) or
open `docs/index.html` directly. It contains the data, styles and JavaScript
needed for the charts and package filters. It makes no network requests
until you follow a link.

The headline uses the integrated package suite. The compatibility table
uses isolated package tests. These counts overlap, so keep them separate.
Switch the performance metric between wall time and peak resident memory.
Each percentage compares the two compilers in the selected run. The
[measurement notes](../reports/round37/README.md) explain why CPU allocation
and host load matter.

## Rebuild a reviewed snapshot

Edit `raw/dashboard.html` for layout or `raw/dashboard.py` for data sources.
Use Python 3.9+ from the repository root.

```sh
python3 raw/dashboard.py
python3 raw/dashboard.py --check
python3 -m unittest discover -s raw
```

Commit the generated page with the source changes. CI detects stale output.
The Pages workflow deploys the docs directory from main. It can also be
started manually on main.

## Release checks

[The release workflow](../.github/workflows/releases.yml) checks GitHub
daily at 09:23 UTC for the two highest stable semantic versions among the
100 most recent upstream releases. It expects Linux x86-64 archives and
GitHub SHA-256 digests. Missing or ambiguous assets stop the job. It
verifies both archives before running the compilers against six packages
from a pinned Blood fork revision with the checkout standard library.

A cache marker skips previously successful scheduled comparisons while
the marker is available. Manual runs always repeat the comparison.
The workflow has read-only repository access. The summary and downloadable
JSON and Markdown reports are available in Actions for 30 days. Raw logs
are excluded. If a package loses a pass or its test count falls, inspect
the draft and reproduce the result locally before sharing it. The workflow
does not post issues or publish unreviewed results to the dashboard.

To change the comparison source, update SOURCE_REV in the release workflow.
Bump the cache key version when changing the package plan or runner logic.
For the local equivalent, see the [release check guide](../reports/round37/README.md).
