import shutil,os,subprocess
R='/home/a3090/blood-r13/'; L=R+'lanes/lua/'
def sub(p,a,b,n=1):
    s=open(p).read(); assert s.count(a)==n,(p,a,s.count(a)); open(p,'w').write(s.replace(a,b))
T1='''test "multiline string call argument keeps the following call suffix" {
    // The '(' check compares against the line where the previous token ends, not where it starts.
    let f: str = "local function f(s) return function(x) return #s + x end end\\n"
    assert_ok_int("${f}return f[[a\\nb]](3)", 6)
    assert_ok_int("${f}return f[==[a\\nb]==](3)", 6)
    assert_ok_int("${f}return f\\"a\\\\\\nb\\"(3)", 6)
    let s: str = "local log = 0\\n"
    s.push("local function f(s) return function(x) return function() return #s + x end end end\\n")
    s.push("local function g() log = log + 1; return 5 end\\n")
    s.push("local x = f[[a\\nb]](g)\\nassert(log == 0 and type(x) == 'function')\\nreturn 1")
    assert_ok_int(s, 1)
}

'''
T2='''test "string.gsub validates its replacement argument even without a match" {
    for repl in ["nil", "true", "false"] {
        assert_err(run_lua("return string.gsub('abc', 'x', $repl)"), "bad argument #3 to 'gsub'")
        assert_err(run_lua("return string.gsub('abc', 'b', $repl, 0)"), "bad argument #3 to 'gsub'")
    }
    assert_ok_str("return (string.gsub('abc', 'x', 1))", "abc")
    assert_ok_str("return (string.gsub('abc', 'x', {}))", "abc")
    assert_ok_str("return (string.gsub('abc', 'x', print))", "abc")
}

'''
def p1(d,test=True):
    f=d+'/pkg/lua/lexer.blood'
    sub(f,'''                let tok: Token = Token { kind: .String, line: start_line, num: 0.0, bytes: move bs }
''','''                // Record the end line so a call suffix on that line still applies.
                let tok: Token = Token { kind: .String, line: c.line, num: 0.0, bytes: move bs }
''')
    sub(f,'''            let start_line: u32 = c.line
            let bs: Vec<u8> = c.read_short_string(src, b)?
            let tok: Token = Token { kind: .String, line: start_line, num: 0.0, bytes: move bs }
''','''            let bs: Vec<u8> = c.read_short_string(src, b)?
            let tok: Token = Token { kind: .String, line: c.line, num: 0.0, bytes: move bs }
''')
def t1(d): sub(d+'/pkg/lua/lua_tests.blood','test "__index table and function" {',T1+'test "__index table and function" {')
def p2(d): sub(d+'/pkg/lua/stdlib.blood','''                fail runtime_err("bad argument #3 to 'gsub' (string/function/table expected)")
            }
''','''                fail runtime_err("bad argument #3 to 'gsub' (string/function/table expected)")
            }
            if args[2] is .Nil || args[2] is .Bool(_) {
                fail runtime_err("bad argument #3 to 'gsub' (string/function/table expected)")
            }
''')
def t2(d): sub(d+'/pkg/lua/lua_tests.blood','test "pattern gsub empty match makes progress" {',T2+'test "pattern gsub empty match makes progress" {')
import sys
if sys.argv[1]=='tests': t1(R+'c1/src'); t2(R+'c1/src')
else:
    p1(R+'c1/src'); p2(R+'c1/src')
    for slug,fs in (('lua-multiline-string-call',(p1,t1)),('lua-gsub-repl-check',(p2,t2))):
        w=L+'w'; shutil.rmtree(w,ignore_errors=True); os.makedirs(w+'/b/pkg'); os.makedirs(w+'/a/pkg')
        shutil.copytree(R+'head/pkg/lua',w+'/b/pkg/lua'); shutil.copytree(R+'head/pkg/lua',w+'/a/pkg/lua')
        for f in fs: f(w+'/b')
        o=subprocess.run(['diff','-ruN','a','b'],cwd=w,stdout=subprocess.PIPE).stdout
        open(L+slug+'.patch','wb').write(o); print(slug,len(o))
