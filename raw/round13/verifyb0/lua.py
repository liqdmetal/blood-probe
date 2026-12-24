import subprocess,sys
L='/home/a3090/blood-r13/lanes/verifyb0/'
B=sys.argv[1]
cases=["local f=function(s) return function(x) return #s+x end end return print(f[[a\nb]](3))",
"local f=function(s) return function(x) return function() return 9 end end end; local g=function() return 5 end x=f[[a\nb]](g)() print(type(x),x)",
"local f=function(s) return function(x) return #s+x end end print(f\"a\\\nb\"(3))",
"local f=function(s) return function(x) return #s+x end end print(f[==[\nab]==](3))",
"local f=function(s) return function(x) return #s+x end end print(f[[a\nb]]\n(3))",
"local f=function(s) return function(x) return #s+x end end print(f--[[x\ny]](3))",
"local f=function(s) return function(x) return x end end print(f{1,\n2}(3))",
"local f=function(s) return s end print((f)([[a\nb]]):len())",
"local s={} s[ [[a\nb]] ]=function(x) return x end print(s[ [[a\nb]] ](4))",
"local a='x' local t={m=function(self,x) return function(y) return x..y end end} print(t:m[[a\nb]](\"c\"))",
"error([[a\nb]]) ",
"local x = [[a\nb]] +",
"print(pcall(string.gsub,'abc','x',nil))","print(pcall(string.gsub,'abc','x',true))","print(pcall(string.gsub,'abc','b',nil))",
"print(pcall(string.gsub,'abc','b','x',0))","print(pcall(string.gsub,'abc','b',nil,0))","print(pcall(string.gsub,'abc','x'))",
"print(pcall(string.gsub,'abc','x',12))","print(pcall(string.gsub,'abc','x',{}))","print(pcall(string.gsub,'abc','[',nil))","print(pcall(string.gsub,'abc','x',nil,{}))",
"print(('abc'):gsub('b',function() return nil end))","print(('abc'):gsub('b',function() return false end))","print(pcall(string.gsub,'abc','b',function() return true end))","print(pcall(string.gsub,'abc','x',print))",
"print(type(math.sinh),type(math.cosh),type(math.tanh))","print(math.tanh(0.5))"]
for c in cases:
    a=subprocess.run([L+B],input=c.encode(),capture_output=True).stdout.decode().strip()
    r=subprocess.run(['/home/a3090/blood-r13/reflua/lua-5.1.5/src/lua','-'],input=c.encode(),capture_output=True); r=(r.stdout+r.stderr.split(b'stack traceback')[0]).decode().strip()
    print(repr(c),'\n   B',repr(a),'\n   P',repr(r))
