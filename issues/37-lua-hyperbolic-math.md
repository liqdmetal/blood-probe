**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```lua
print(type(math.sinh), type(math.cosh), type(math.tanh))
print(math.tanh(0.5))
```

**Expected vs actual**
- Expected, from Lua 5.1.5: `function function function`, then `0.46211715726001`.
- Actual: `nil nil nil`, then `attempt to call field 'tanh' (a nil value)`.

The Lua 5.1 manual lists all three in section 5.6. The README of `pkg/lua` names `math` as supported, and its "Known gaps and Lua 5.1 differences" section doesn't mention them.

**Kind**

A small missing feature, or one line for the list of gaps if they were left out on purpose. The entries would go in `MathFn`, `native_info` and `registered_builtins` in `types.blood`, and in `call_math` in `stdlib.blood`. I didn't find `sinh`, `cosh` or `tanh` functions in `std` to call, so I haven't written a patch.
