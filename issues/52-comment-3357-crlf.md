Your guess is right: the combined case still misses, because of the separate `--crlf` routing (#1370). Built from `dev` 06bc8114, with `foo\b{end}.` on `foo bar\r\n`:

| build | no flag | `--engine auto` | `--crlf` | both |
|---|---|---|---|---|
| `dev` | match | none | none | none |
| `dev` + the patch above | match | match | none | none |
| `dev` + PR #1475 | match | none | match | none |
| `dev` + both | match | match | match | match |

`rg 16.0.0` matches in all four. So the two fixes are independent and both are needed for the last column. They apply together without conflicts. I ran only this case on the combined build, not the test suites.
