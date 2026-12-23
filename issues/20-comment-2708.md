Follow-up with a bit more differential data — refining the scope of the two classes.

## 1. The `'<'`-preceded URL part: bmd follows the GFM spec text, cmark-gfm/GitHub are more permissive

GFM 0.29 §"Autolinks (extension)":

> All such recognized autolinks can only come at the beginning of a line, after whitespace, or
> any of the delimiting characters `*`, `_`, `~`, and `(`.

`bmd` implements exactly that list (plus `"` and `'`, `pkg/md/autolink.blood:177`). So for
`<https://foo.bar/baz bim>` bmd prints the literal text, which is also what the spec's own
expected output for examples 610/614 says; cmark-gfm links the URL (and so does GitHub's live
renderer — `POST /markdown` returns `<p>&lt;<a href="https://foo.bar/baz">https://foo.bar/baz</a> bim&gt;</p>`).

Measured boundary characters (`<c>https://a.b/x` — does the tool emit an `<a>`?):

| preceding char | `bmd --gfm` | `cmark-gfm` |
|---|---|---|
| whitespace, `*`, `_`, `~`, `(`, `"`, `'` | link | link |
| `<` `\|` `=` `,` `:` `;` `/` `>` `{` `}` | no link | link |
| `[` | no link | no link |

So this half is "bmd = spec text, cmark-gfm = GitHub behaviour". Fine either way, but if bmd
wants to render like GitHub (which the rest of GFM mode does byte-for-byte), the boundary set is
the only difference.

## 2. Related break: `www.<single-label>` is not autolinked

```sh
printf 'www.example\n' | bmd --gfm --html --unsafe-html   # <p>www.example</p>
printf 'www.example\n' | cmark-gfm --unsafe -e autolink     # <p><a href="http://www.example">www.example</a></p>
```

GitHub's renderer links `www.example` and `www.x` too. `bmd`'s `auto_domain` counts periods only
after the `www.` prefix, so a single-label host fails; GFM says a valid domain "must have at
least one period" (ambiguous whether the `www.` period counts; cmark-gfm counts it). Both agree
on `WWW.X` (no link, case-sensitive prefix) and `www.x_y.z` (no link). Distinct root cause from
the escapes, so probably a separate issue — noting it here because it came out of the same pass.

## 3. Backslash escapes — unchanged, the clearly wrong case

```sh
printf 'a\_b@c.de\n'             | bmd --gfm --html --unsafe-html   # <p>a_<a href="mailto:b@c.de">b@c.de</a></p>
printf 'a\_b@c.de\n'             | cmark-gfm --unsafe -e autolink  # <p><a href="mailto:a_b@c.de">a_b@c.de</a></p>
printf 'foo\+@bar.example.com\n' | bmd --gfm --html --unsafe-html   # <p>foo+@bar.example.com</p>  (plain)
printf 'foo\+@bar.example.com\n' | cmark-gfm --unsafe -e autolink  # <p><a href="mailto:foo+@bar.example.com">foo+@bar.example.com</a></p>
```

GitHub's renderer agrees with cmark-gfm on both. A partial link (`b@c.de` inside `a_b@c.de`) is
the part I'd fix first regardless of the boundary decision above.

## 4. Fuzz pass

2,400 generated GFM documents (3 seeds × 800, random mixes of inline/block constructs) diffed
against cmark-gfm: every diff fell into (a) task-list checkbox attribute order, (b) CommonMark
0.29-vs-0.31 entity range (`&#87654321;`, `&#0;`, `&#x110000;`), (c) the escaped-email class
above, (d) `www.<single-label>`. Nothing else.
