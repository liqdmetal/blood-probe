import dl
from dl import *
T=[ 'local f=function(s) return function(x) return x end end local g=function() print"g called" return 5 end local x=f[[a\nb]](g) print(type(x), x==g)',
 'local f=function(s) return function(x) return #s+x end end return print(f[[a\nb]](3))',
 'print((("abc"):gsub("x",nil)))','print(pcall(string.gsub,"abc","x",nil))','print(pcall(string.gsub,"abc","b",nil))',
 'print(type(math.sinh),type(math.cosh),type(math.tanh))','print(math.tanh(0.5))',
 'local a={} a[1.5]=1 a["1.5"]=2 print(a[1.5],a["1.5"])',
 'local function g(...) return select("#",...) end print(g(nil,nil),g((nil)),g(g()),(g(1,2,3)))',
 'print(#arg)']
import os
for e in ('pr_lua_old','pr_lua'):
    print('==',e)
    for c in T: print(repr(c[:90]),blood([c],10000000,L+e)[0][:160],ref([c])[0][:160] if e=='pr_lua' else '')
