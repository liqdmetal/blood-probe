## Summary

On Windows, `bfd -p/--full-path` matches the pattern against paths joined with `/`
(`sub/deep/f.txt`), while `bfd` prints search results with `\` (`sub\deep\f.txt`) and expands
`-x`/`-X` placeholders with `\` too (`.\sub\deep\f.txt`). `fd` on Windows does the opposite:
it emits and matches `\` paths. Because the pattern is a regex, a pattern copied from `bfd`'s
own output, or one written for `fd` on Windows, finds nothing with `-p`.

On Linux both tools agree on `/`.

## Environment

- `bfd 0.1.2` windows-x86_64 (`bfd-0.1.2-windows-x86_64.zip`, sha256 `2b2223998b15f241ede0acb452506402a9871cc294ff217192620f34b6d20d4e`)
- `fd 10.5.2` x86_64-pc-windows-msvc
- Windows 11, Git Bash
- Tree: `a.txt`, `sub/b.txt`, `sub/deep/f.txt`; run from the tree root

## Reproduction

`\` inside a regex is an escape (`\d`), so matching a literal backslash needs `\\` in the pattern —
in Git Bash single quotes that is `'sub\\deep'`.

```sh
$ bfd -p 'sub/deep' .
.\sub\deep\
.\sub\deep\f.txt

$ fd  -p 'sub/deep' .
(no match)

$ bfd -p 'sub\\deep' .
(no match)

$ fd  -p 'sub\\deep' .
./sub/deep/
./sub/deep/f.txt
```

| Command | bfd 0.1.2 (Windows) | fd 10.5.2 (Windows) |
|---|---|---|
| `-p 'sub/deep' .` | `.\sub\deep\`, `.\sub\deep\f.txt` | — |
| `-p 'sub\\deep' .` | — | `./sub/deep/`, `./sub/deep/f.txt` |
| plain `bfd f.txt` / `fd f.txt` output | `sub\deep\f.txt` | `sub/deep/f.txt` |
| `-x echo 'G[{}]'` argv | `G[.\sub\deep\f.txt]` | `G[./sub/deep/f.txt]` |
| `-X echo 'G[{}]'` argv | `G[.\sub\deep\f.txt]` | `G[./sub/deep/f.txt]` |

So `bfd -p` cannot match the native path form of its own output:

```sh
$ bfd f.txt
sub\deep\f.txt
$ bfd -p 'sub\\deep' .    # same path, no result
```

Placeholders agree with what is printed (`\`), so only `-p` is on the other convention.

## Linux (for comparison, bfd 0.1.2 linux-x86_64)

```sh
$ bfd -p 'sub/deep' .
./sub/deep/
./sub/deep/f.txt
$ bfd f.txt -x echo 'G[{}]'
G[./sub/deep/f.txt]
```

Consistent with fd on Linux.

## Expected

`-p` should match against the path in the same form `bfd` prints and passes to `-x`/`-X` (on
Windows that is `\`, as `fd` does), or accept either separator. Right now a `/` pattern works
and a `\` pattern — the only form `bfd` itself prints — does not.
