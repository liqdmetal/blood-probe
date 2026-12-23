Reading the dev source: `apps/bjq/README.md` line 31 and the `--help` text in `apps/bjq/main.blood` now describe `-b`/`--binary` as "(no-op; `bjq` always writes raw bytes without CRLF translation)". So LF output on Windows is intended and deliberate — the 0.1.1 `--help` just didn't say it.

That leaves the `Verify` block on the site page (`https://blood-lang.org/bjq.md`):

```sh
bjq -c 'select(.status >= 400) | {id: .user.id, path, ms}' access.ndjson | shasum -a 256
jq  -c 'select(.status >= 400) | {id: .user.id, path, ms}' access.ndjson | shasum -a 256
```

which can never match on Windows because `jq.exe` writes CRLF. A one-line note under it would fix that, e.g.:

> On Windows, `bjq` writes LF and `jq` writes CRLF; strip `\r` from the jq output (or compare after `tr -d '\r'`) for the two checks to match.

Happy if you want to treat this as a docs-only item and close.
