## Summary

`bjq`'s `walk` evaluates its filter eagerly compared with jq 1.8.2's stdlib `walk`:

1. In the object branch, an output the filter produces after its first one is still evaluated, so an
   error in that later output raises where jq never demands it.
2. On scalar leaves, values the filter emits before a later error are dropped instead of being
   written first.

jq defines `walk` as:

```jq
def walk(f):
  . as $in
  | if type == "object" then
      reduce keys_unsorted[] as $key ( {}; . + { ($key): ($in[$key] | walk(f)) } ) | f
    elif type == "array" then map( walk(f) ) | f
    else f
    end;
```

`reduce` takes the first output of its update (it never pulls a second one — and so never reaches a
trailing `error`), and `else f end` streams `f`'s outputs straight to the output.

## Environment

- `dev` HEAD `5fe4578751c9` (2026-12-23T15:27Z), Linux x86_64: `blood load --stage-only .` then
  `blood build bjq.main` with the v0.0.19 release compiler → `bjq 0.1.2`
- `jq 1.8.2` linux-amd64 (sha256 `b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f`)
- also reproduces on the published `bjq 0.1.1` windows-x86_64 build

## Reproduction (bjq 0.1.2 dev vs jq 1.8.2)

Error from a later generator output is raised instead of the value jq uses:

```sh
$ bjq-dev -c '{"a":1} | walk(if type == "number" then (5, error("boom")) else . end)'
jq: error (at <stdin>:0): boom        # rc 5, no stdout

$ jq -c '{"a":1} | walk(if type == "number" then (5, error("boom")) else . end)'
{"a":5}                               # rc 0
```

Nested objects behave the same: `{"a":{"b":1}} | walk(if type == "number" then (5, error("boom")) else . end)`
→ jq `{"a":{"b":5}}` rc 0; bjq rc 5, no output. Same with `(. + 1, error("boom"))` → jq `{"a":2}`.

Values emitted before a fault are dropped (ordinary operators keep them: `1, (1/0)` prints `1` then
errors in both tools):

```sh
$ bjq-dev -c '"x" | walk(if type == "string" then ("a", "b", error("boom")) else . end)'
jq: error (at <stdin>:0): boom        # rc 5, no stdout

$ jq -c '"x" | walk(if type == "string" then ("a", "b", error("boom")) else . end)'
"a"
"b"
jq: error (at <stdin>:0): boom        # rc 5
```

Also: `[1,2] | walk(if type == "array" then (sort, error("boom")) else . end)` → jq prints `[1,2]`
then errors; bjq prints nothing, errors. `1 | walk(1, error("boom"))` → jq prints `1`, bjq nothing.

## Notes

- On 0.1.1 the object branch also took the **last** output of the filter:
  `{"a":1} | walk(if type == "number" then (5, 6) else . end)` gave `{"a":6}` vs jq's `{"a":5}`.
  That specific case now matches jq on dev; only the eager evaluation of the remaining outputs is
  left (it shows up when a later output errors).
- `reduce` itself matches jq in these cases on dev (`reduce (1) as $x (0; ($x, error("e")))` is the
  same in both), so this looks specific to `walk`'s implementation rather than the evaluator.
