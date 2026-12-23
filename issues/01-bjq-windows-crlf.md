## Summary

On Windows, `bjq 0.1.1` writes LF line endings while `jq 1.8.2` for Windows writes CRLF, so the
"Verify" recipe in the bjq README (`bjq … | shasum` == `jq … | shasum`) cannot match byte for byte
on Windows even when the JSON values are identical. On a 15.7 MB NDJSON the only difference in the
output is one `\r` per line.

## Environment

- `bjq 0.1.1` (`bjq-0.1.1-windows-x86_64.zip`, sha256 `4f73790c929e071a7b9dd4f7eec625f840b4d39ed614bacf6ab5cd69fba89ae4`), Blood 0.0.19
- `jq 1.8.2` (`jq-win64.exe`, sha256 `a6fc67fedaf9128a3309a1e2ebb8b986aeccf70122ee46d2cb4849e423f0c627`)
- Windows 11 x64 (Git Bash)

## Minimal reproduction

```sh
printf '{"a":1}\n' > one.json

$ bjq.exe -c .a one.json | od -An -tx1
 31 0a                    # "1\n"
$ jq.exe  -c .a one.json | od -An -tx1
 31 0d 0a                 # "1\r\n"
```

On a 129,643-record / 15.7 MB NDJSON:

```sh
$ bjq.exe -c 'select(.score > 95) | .id' ndjson15.ndjson | wc -c
39760
$ jq.exe  -c 'select(.score > 95) | .id' ndjson15.ndjson | wc -c
46222
$ diff <(bjq.exe -c 'select(.score > 95) | .id' ndjson15.ndjson) <(jq.exe -c 'select(.score > 95) | .id' ndjson15.ndjson | tr -d '\r')
# (no output: 6,462 lines, difference is exactly 6,462 CR bytes)
```

## Expected vs actual

- Expected: either jq-compatible output bytes on Windows (CRLF), or the README/Verify section says
  Windows output is LF-only and byte comparisons with `jq` need `\r` stripped.
- Actual: output is LF-only; the documented `bjq … | shasum` vs `jq … | shasum` check fails on
  Windows for every query.

## Also noticed in the same 0.1.1 vs 1.8.2 differential run (minor, not Windows-specific)

- `bjq -n '-0'` prints `-0`, `bjq -n '-0.0'` prints `-0`; jq 1.8.2 prints `0` and `0.0`
  (`0 * -1` is `-0` in both).
- `1 | ltrimstr("x")` and `1 | rtrimstr("x")` return `1`; jq 1.8.2 exits 5 with
  `startswith() requires string input` / `endswith() requires string input` (same for `null`).
- Everything else in a 62-expression matrix matched jq (numbers/floats, unicode, regex, `@csv/@tsv/@uri/@base64/@sh`, `-s/-R/-n/--arg/--argjson`, `walk`, `del`, `bsearch`, `transpose`, `until/while`).
