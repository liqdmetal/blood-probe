## Summary

In `--gfm` mode, `bmd`'s extended autolinks diverge from `cmark-gfm` (the GFM reference
implementation) in two ways:

1. A backslash escape inside a URL/email candidate is not resolved before autolinking:
   `a\_b@c.de` links only `b@c.de` (wrong address in `href` and wrong label), and
   `foo\+@bar.example.com` is not linked at all.
2. A URL preceded by a literal `<` is not autolinked: `<https://foo.bar/baz bim>` and
   `foo <https://x.y`.

## Environment

- `dev` HEAD `12cb7cf5d3`, Linux x86_64, v0.0.19 release compiler → `bmd 0.1.0` (`pkg/md`)
- reference: `cmark-gfm 0.29.0.gfm.13` built from tag, run as
  `cmark-gfm --unsafe -e autolink -e table -e strikethrough -e tagfilter -e tasklist`
- CommonMark mode is not affected: `bmd --commonmark --html --unsafe-html` matches all 652
  examples of CommonMark 0.31.2 `spec.json` byte for byte.

## Reproduction

Escaped character inside an email candidate:

```sh
$ printf 'a\\_b@c.de\n' | bmd --gfm --html --unsafe-html
<p>a_<a href="mailto:b@c.de">b@c.de</a></p>

$ printf 'a\\_b@c.de\n' | cmark-gfm --unsafe -e autolink -e table -e strikethrough -e tagfilter -e tasklist
<p><a href="mailto:a_b@c.de">a_b@c.de</a></p>
```

```sh
$ printf 'foo\\+@bar.example.com\n' | bmd --gfm --html --unsafe-html
<p>foo+@bar.example.com</p>

$ printf 'foo\\+@bar.example.com\n' | cmark-gfm --unsafe -e autolink -e table -e strikethrough -e tagfilter -e tasklist
<p><a href="mailto:foo+@bar.example.com">foo+@bar.example.com</a></p>
```

URL after a literal `<`:

```sh
$ printf '<https://foo.bar/baz bim>\n' | bmd --gfm --html --unsafe-html
<p>&lt;https://foo.bar/baz bim&gt;</p>

$ printf '<https://foo.bar/baz bim>\n' | cmark-gfm --unsafe -e autolink -e table -e strikethrough -e tagfilter -e tasklist
<p>&lt;<a href="https://foo.bar/baz">https://foo.bar/baz</a> bim&gt;</p>
```

`foo <https://x.y` behaves the same way (`cmark-gfm`: `foo &lt;<a href="https://x.y">…`;
`bmd`: plain text). The same inputs appear as CommonMark spec examples 602/606 and GFM spec
examples 610/614.

## Where it comes from

- `bare_next_from` / `auto_email_at` run over the raw source slice during the single inline
  pass (`pkg/md/inline.blood:261`), so `\` escape bytes are still present when the email/URL
  span is matched; the escape is only resolved later for text output.
- `url_start` checks the byte before the scheme against `auto_boundary`
  (`pkg/md/autolink.blood:177-186`: whitespace, `*`, `_`, `~`, `(`, `"`, `'`); `<` is not in
  the set, so any candidate that follows a literal `<` is skipped.

## Scope of the probe

Running `bmd --gfm --html --unsafe-html` against cmark-gfm over CommonMark 0.31.2 (652) + GFM
0.29 (648) examples: **1316/1324 outputs identical**. The 8 remaining differences are the two
autolink classes above (4 examples) and task-list checkbox serialization (4 examples): `bmd`
emits `<input disabled="" type="checkbox">` where cmark-gfm emits
`<input type="checkbox" disabled="" />` — semantically equal HTML5, possibly intentional
(noting only because the other GFM outputs match cmark-gfm byte for byte, including `<hr />`).
