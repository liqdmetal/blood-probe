# Round 30 - Blood Browser and XML

[Blood Browser](https://github.com/context-dot-dev/blood-browser) is a headless
browser with its own engine. Use Linux or WSL for MCP. The
[Windows CLI](https://github.com/context-dot-dev/blood-browser/blob/7de0bf2d81da4c5505af7010505c4ca4ab850599/docs/WINDOWS.md)
supports extraction.

## Reproduce the offline browser check

Use Python 3.9+ and a Linux executable. For Linux x64, download
`blood-browser-linux-x64.gz`, `NOTICES.txt` and `SHA256SUMS` from
[release v0.1.4](https://github.com/context-dot-dev/blood-browser/releases/tag/v0.1.4)
into a clean directory. Run there:

```sh
grep ' blood-browser-linux-x64.gz$' SHA256SUMS | sha256sum -c - &&
gzip -dc blood-browser-linux-x64.gz > blood-browser &&
chmod +x blood-browser
```

From the probe root pass the executable path:

```sh
python3 raw/round30/browser.py /path/to/blood-browser
```

The probe starts a temporary loopback fixture and gives the browser a temporary
home, an origin restriction and six MCP tools. It checks discovery, opens the
form, reads the accessibility tree, fills a quantity, selects a book, clicks
Calculate and extracts the result. JavaScript parses XML with DOMParser and
computes the total. Expect `Books & pens: 42`. No model, credentials, external
page, persistent MCP registration or third-party Python packages are needed.
This checks deterministic actions on one fixture. Model quality, broader site
compatibility and throughput remain untested.

## Blood package coverage

The browser's [XML reader](https://github.com/context-dot-dev/blood-browser/blob/7de0bf2d81da4c5505af7010505c4ca4ab850599/pkg/html/xml.blood)
decodes individual references during validation. Its [lockfile](https://github.com/context-dot-dev/blood-browser/blob/7de0bf2d81da4c5505af7010505c4ca4ab850599/package.lock)
pins Blood XML to v0.0.21. The released browser was tested separately from
[the XML patch](https://github.com/liqdmetal/blood/commit/442c95fb32b5a142ee48e4f46f9d35cdbc9defc5).
The package regression checks zero allocations for the five predefined
standalone references plus correctness on incomplete, unknown, numeric and mixed input.

Run `bash raw/check-packages.sh /path/to/blood --integrated` on the patched
fork. This mode now covers 25 packages, adding noise, pool, trie, cbor, msgpack
and xml. Historical patch replay stays at 19 packages.
