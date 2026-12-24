**Version**
`dev` at 9dff1fc1, built with `blood 0.0.21`

**Platform**
Linux x86_64

**Minimal reproduction**
```sh
blood build apps/luarun -o luarun      # program below
cat > a.lua <<'EOF'
local f = function(s) return function(x) return #s + x end end
print(f[[a
b]](3))
EOF
cat > b.lua <<'EOF'
local f = function(s) return function(x) return function() return 9 end end end
local g = function() return 5 end
x = f[[a
b]](g)()
print(type(x))
EOF
./luarun < a.lua; ./luarun < b.lua
```
<details><summary>Test program: <code>apps/luarun</code>, runs the Lua chunk on stdin</summary>

`package.blood`
```blood
Package {
    name: "luarun"
    src: "."
    entry: "luarun.main"
    ffi: Ffi {}
    deps: [Dep { name: "lua" }]
}
```
`main.blood`
```blood
namespace luarun

pub fn main() -> u8 needs { std.os.Libc } fails { std.os.Errno } {
    std.os.filter { s, mut o =>
        match (try lua.Vm.new()) {
            .Ok(v) => {
                let vm = v
                match (try vm.eval(s)) {
                    .Ok(_) => o.push_str("OK\n"),
                    .Err(e) => { o.push_str("ERR "); o.push_str("${e}"); o.push_byte('\n') },
                }
                for l in vm.take_output() { o.push_str(l); o.push_byte('\n') }
            },
            .Err(_) => o.push_str("VMERR\n"),
        }
    }?
    0
}
```
</details>

**Expected vs actual**

| file | `pkg/lua` | Lua 5.1.5 |
|---|---|---|
| `a.lua` | `ERR [string]:3: expected ')'` | `6` |
| `b.lua` | `function`, with no error | `number` |

`b.lua` is the worse one: `x` gets only `f[[...]]`, and `(g)()` runs as a separate statement.

The Lua 5.1 manual (2.5.8) forbids a line break only before the `(` of a call. Here `(` is on the line where the string ends. Short strings with a backslash-newline, `[==[` strings and method calls (`t:m[[...]](x)`) fail the same way.

**Cause**

`lex_all` in `pkg/lua/lexer.blood` records a string token with the line where it *starts*. `suffixed_expr` in `parser.blood` then compares the line of `(` with it, and takes the call for a new statement. PUC Lua compares with the line where the last token ended.

The patch records the end line for both kinds of string. A `(` on a new line after the string is still refused, as before.

**Tested**

- `blood test pkg/lua`: 169 of 169, together with the patch for `string.gsub` that I'm reporting separately. The new test fails without the source change.
- 20,000 programs with random line breaks against Lua 5.1.5: 5,344 differed before, 121 after. The six of those I looked at are a different matter: `{ F⏎(1) }`, which PUC Lua accepts through a lookahead quirk.

Open PR #3320 rewrites `lua_tests.blood`, so the test part may need a small merge.

**Patch**

```diff
--- a/pkg/lua/lexer.blood
+++ b/pkg/lua/lexer.blood
@@ -433,7 +433,8 @@
                 let start_line: u32 = c.line
                 c.pos = next_i
                 let bs: Vec<u8> = c.read_long(src, level, .Str, start_line)?
-                let tok: Token = Token { kind: .String, line: start_line, num: 0.0, bytes: move bs }
+                // Record the end line so a call suffix on that line still applies.
+                let tok: Token = Token { kind: .String, line: c.line, num: 0.0, bytes: move bs }
                 c.push_token(mut out, move tok)?
             } else {
                 c.push_token(mut out, Token.simple(.LBracket, c.line))?
@@ -471,9 +472,8 @@
                 fail c.err("unexpected symbol near '~'")
             }
         } else if b == '"' || b == '\'' {
-            let start_line: u32 = c.line
             let bs: Vec<u8> = c.read_short_string(src, b)?
-            let tok: Token = Token { kind: .String, line: start_line, num: 0.0, bytes: move bs }
+            let tok: Token = Token { kind: .String, line: c.line, num: 0.0, bytes: move bs }
             c.push_token(mut out, move tok)?
         } else if b == '.' {
             if c.pos + 1 < n && src[c.pos + 1] == '.' {
--- a/pkg/lua/lua_tests.blood
+++ b/pkg/lua/lua_tests.blood
@@ -330,6 +330,19 @@
     assert_ok_int(s, 2)
 }
 
+test "multiline string call argument keeps the following call suffix" {
+    // The '(' check compares against the line where the previous token ends, not where it starts.
+    let f: str = "local function f(s) return function(x) return #s + x end end\n"
+    assert_ok_int("${f}return f[[a\nb]](3)", 6)
+    assert_ok_int("${f}return f[==[a\nb]==](3)", 6)
+    assert_ok_int("${f}return f\"a\\\nb\"(3)", 6)
+    let s: str = "local log = 0\n"
+    s.push("local function f(s) return function(x) return function() return #s + x end end end\n")
+    s.push("local function g() log = log + 1; return 5 end\n")
+    s.push("local x = f[[a\nb]](g)\nassert(log == 0 and type(x) == 'function')\nreturn 1")
+    assert_ok_int(s, 1)
+}
+
 test "__index table and function" {
     let s: str = "local proto = { a = 10 }; local t = setmetatable({}, { __index = proto }); "
     s.push("local t2 = setmetatable({}, { __index = function(_, k) return k .. '!' end ")
```
