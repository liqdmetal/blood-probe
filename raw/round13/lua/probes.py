from dl import *
T=r'''
S(string.format("%c",300))
S(string.format("%c",-1))
S(string.format("%5c|%-5c|",65,66))
print(math.sinh,math.cosh,math.tanh)
S(type(table.foreach),type(table.foreachi),type(table.setn),type(math.mod),type(string.gfind),type(string.dump),type(gcinfo),type(newproxy))
print(math.modf(-3)) print(math.modf(-0.0)) print(math.modf(3)) print(math.modf(-math.huge))
P(string.gsub,"abc","x",nil)
P(string.gsub,"abc","x",true)
P(string.gsub,"abc","b",true)
a=1;;b=2
;
local f=function(x) return x end; local g=function() return 7 end; local y=f
(g)()  print(y)
local f=function(s) return function(x) print(s,x) return x end end; f[[a
b]](3)
local f=function(s) return function(x) print(#s,x) return function() return 9 end end end; local g=function() return 5 end x=f[[a
b]](g)() print(type(x),x)
local f=function(s) return function(x) return s..x end end; print(f"a\
b"(3))
local o={m=function(self,x) return x end} print(o:m
(3))
P(function() return tonumber("0x10",16) end)
S(tonumber("-7",8)) S(tonumber("7",8),tonumber("8",8),tonumber("zz",36),tonumber(" 11 ",2),tonumber("1e1",16),tonumber("1.0",3))
S(tonumber("0x")) S(tonumber("1e")) S(tonumber(".5")) S(tonumber("5.")) S(tonumber(".")) S(tonumber("0x1p4")) S(tonumber("inf")) S(tonumber("nan")) S(tonumber("infinity"))
print(1..2)
print(3 .. 4)
local t=setmetatable({},{__newindex=function() print"ni" end}) t[nil]=1
local t=setmetatable({},{__newindex=function() print"ni" end}) t[0/0]=1
local t={} print(t[nil],t[0/0])
local t=setmetatable({},{__index=function(t,k) return tostring(k) end}) print(t[nil],t[1])
S(tostring(setmetatable({},{__tostring=function() return 5 end})))
S(tostring(setmetatable({},{__tostring=function() return nil end})))
print(setmetatable({},{__tostring=function() return 5 end}))
tostring=function() return "X" end print(1,{})
S(#"abc", -"2", -"0x10", "10"+5, "3"*"4", 10 .. "", 2^-1, -2^2, not 1==2, 1 .. 2 == "12")
P(function() return "a"+1 end) P(function() return {}..1 end) P(function() return 1<"2" end) P(function() return {}<{} end) P(function() return #nil end)
S(string.find("abc","",10)) S(string.find("abc","b",-1)) S(string.find("a.b",".",1,true)) S(string.find("abc","(b)(c)")) S(string.match("abc","()b()"))
S(string.gsub("hello world","o","%%0")) S(string.gsub("abc","%w","%0%0")) S(string.gsub("abc","","-")) S(string.gsub("abc","b*","x"))
P(string.gsub,"abc","(a)","%2") P(string.gsub,"abc","a","%") P(string.find,"a","%") P(string.find,"a","[a") P(string.find,"a","(") P(string.find,"a",")") P(string.find,"a","%1") P(string.match,"aa","()%1")
S(string.rep("ab",3), string.rep("ab",-1), string.rep("ab",0)) S(string.byte("abc",0,10)) S(string.sub("hello",-3), string.sub("hello",2,-2), string.sub("hello",0), string.sub("hello",10))
P(string.char,256) P(string.char,-1) S(string.char()) S(string.char(1,2,255))
S(math.max(1,0/0),math.min(0/0,1),math.fmod(-5,3),-5%3,5%-3,5%math.huge,-5%math.huge,math.fmod(5,0))
S(math.frexp(0),math.frexp(8)) S(math.frexp(-0.3)) S(math.ldexp(0.5,4)) S(math.floor(-3.5),math.ceil(-3.5),math.ceil(-0.5)) print(math.ceil(-0.5),-0.0,0/0==0/0)
S(select(-1,1,2,3)) P(select,0,1) S(select(2,1,2,3)) S(select('#')) P(select,-5,1) S(select(5,1)) S(select('#',nil,nil))
S(unpack({1,2,3},2)) S(unpack({1,2,3},2,5)) S(unpack({},1,0)) P(unpack,{},1,1e8)
for i=3,1 do print(i) end for i=1,3,-1 do print(i) end for i=3,1,-1 do print(i) end for i="1","2" do print(i,type(i)) end
P(function() for i=1,"x" do end end) P(function() for i={},1 do end end)
for i=1,2,0/0 do print(i) end print"x"
S(table.concat({1,2,3},",",2,3)) S(table.concat({},",")) P(table.concat,{1,{},3}) P(table.concat,{1,2},",",1,3) S(table.concat({1.5,"a",2}))
local t={5,2,8,1} table.sort(t) print(unpack(t)) table.sort(t,function(a,b) return a>b end) print(unpack(t)) P(table.sort,{1,"a"}) P(table.sort,{3,2,1},1)
S(pcall(error)) S(pcall(error,nil)) S(pcall(error,"x",0)) S(xpcall(function() error({}) end,function(e) return type(e) end)) S(xpcall(function() return 1,2,3 end,print))
S(pcall(assert,false)) S(pcall(assert,nil,"m")) S(pcall(assert,1,2,3)) S(pcall(assert))
S(string.format("%q",'a"\\\n\r\0b')) S(string.format("%5.2s|%-5s|%.0s","abc","d","zz")) S(string.format("%#x %#o %+d % d %05d %-5d| %.3d %x",255,8,5,5,-42,42,7,-1)) 
S(string.format("%g %g %G %e %.0f %#.0f %a",1e20,0.0001,1e-10,12345.678,2.5,3,1))
P(string.format,"%y",1) P(string.format,"%d","x") P(string.format,"%d") P(string.format,"%") P(string.format,"%10") S(string.format("%5%"))
S(string.format("%s %s",nil,true)) P(string.format,"%s")
S(string.format("%d","10")) S(string.format("%d",3.9)) S(string.format("%d",-3.9)) S(string.format("%i",2^53)) S(string.format("%u",-1)) S(string.format("%F",1))
local t={} for k in string.gmatch("a=1, b=2","(%w+)=") do t[#t+1]=k end S(unpack(t)) for a,b in ("k=v"):gmatch"(%w)=(%w)" do S(a,b) end for w in ("abc"):gmatch"" do S(w) end for w in ("^a^a"):gmatch"^a" do S(w) end
S(("x"):rep(3)) S(#("x"):rep(3)) S(("%d"):format(3))
local a <const> = 1
goto x
local x = 0x5p1
local x = "\x41\z  a" print(x)
S(getmetatable("").__index==string) S(rawequal("a","a")) S(rawget({5},1)) P(rawset,{},nil,1) P(setmetatable,{}) P(setmetatable,1,{}) S(getmetatable(setmetatable({},{__metatable="p"}))) P(setmetatable,setmetatable({},{__metatable="p"}),{})
S(next({})) S(next({5})) P(next,{},1) S(type(next)) P(ipairs) P(pairs,nil)
local mt={} mt.__eq=function() return true end local a,b=setmetatable({},mt),setmetatable({},mt) print(a==b,a~=b,a==1) local c=setmetatable({},{__eq=function() return true end}) print(a==c)
local mt={__lt=function(a,b) return a.v<b.v end} local a,b=setmetatable({v=1},mt),setmetatable({v=2},mt) print(a<b,a>b,a<=b,a>=b) P(function() return a<1 end)
local mt={__call=function(self,...) return select('#',...),... end} S(setmetatable({},mt)(1,nil,3)) S(pcall(setmetatable({},mt),1))
local mt={__concat=function(a,b) return type(a)..type(b) end} local o=setmetatable({},mt) print(o.."x",1 ..o,o..o,"a".."b"..o)
local mt={__len=function() return 42 end,__unm=function(a,b) return rawequal(a,b) end} local o=setmetatable({},mt) print(#o,-o)
print(([[
x]]):len(), #"\065\10\0", '\a\b\f' == "\7\8\12", 0xff, 0XA, 1e2, .5, 3., 1E+2)
--[==[ x ]] ]=] ]==] print"ok"
local t={f=function() return 1,2,3 end} S(t.f(),t.f()) S((t.f())) local u={t.f(),t.f()} S(#u) u={t.f(),nil} S(#u) u={(t.f())} S(#u)
local function f(...) local a,b=... return b,a,select('#',...) end S(f(1,2,3)) S(f()) S(({f(1)})[3])
local fs={} for i=1,3 do fs[i]=function() i=i+1 return i end end S(fs[1](),fs[1](),fs[2]()) local j=0 fs={} while j<3 do j=j+1 local k=j fs[j]=function() k=k+1 return k end if j==2 then break end end S(fs[1](),fs[2](),fs[2]())
local fs={} local i=0 repeat local k=i fs[#fs+1]=function() return k end i=i+1 until k>=2 S(#fs,fs[1](),fs[3]())
local i,a=1,{} i,a[i]=i+1,20 S(i,a[1],a[2]) local x,y=1,2 x,y=y,x S(x,y)
S(2^53==2^53+1, 1e15, 1e14, 123456789012345, 0.1, 1/3, -1e-5, 1e100, 1/0,-1/0)
print(1e15,1e14,99999999999999,123456789012345,0.1,1/3,-1e-5,1e100,1/0,-1/0,5e-324,1.7976931348623157e308,2^63,-2^63)
return
return 1, 2;
break
do break end
x
f() = 1
(a) = 1
local function f() return 1 end f()
local x = {1,2;3,} print(#x)
local x = {,} 
print(#{n=1,[1]=2,3})
if nil then elseif false then else print"e" end while false do end repeat until true for k,v in pairs{} do end do end
local s="" for i=1,3 do for j=1,3 do if j==2 then break end s=s..i..j end end print(s)
P(function() local t=setmetatable({},{__index=function(t,k) error("boom",0) end}) return t.x end)
print(type(coroutine),type(os),type(load),type(loadstring),type(getfenv))
print(string.find("a\0b","%z")) S(string.match("a\0b","[%z]b")) S(string.find("a\0b","b",1,true))
print(table.maxn({1,2,[10]=1,[2.5]=1}), table.maxn{}, table.getn{1,2})
S(table.remove({})) S(table.remove({1,2,3})) S(table.remove({1,2,3},1)) local t={1,2,3} S(table.insert(t,2,9)) S(unpack(t)) P(table.insert,t) P(table.insert,t,1,2,3)
return (...)
print(...) print(select('#',...))
print(math.pi,math.huge,math.log(8,2),math.log10(1000),math.deg(math.pi),math.rad(180),math.sqrt(2),math.exp(1),math.atan2(1,-1),math.pow(2,10))
local x = [=[ a ]] ]=] print(x) print(#[[

a]])
local a = {} a.b = {} function a.b.c(x) return x end function a.b:d(x) return self==a.b,x end S(a.b.c(1)) S(a.b:d(2))
print(("a"):upper(),("Ab"):lower(),("abc"):reverse(),("a b"):len())
print(tostring(nil),tostring(true),tostring("x"),tostring(12)) P(tostring) P(type) P(tonumber) S(tonumber(nil)) S(tonumber("10",nil)) S(tonumber({}))
P(tonumber,{},8) P(tonumber,"1",1) P(tonumber,"1",37) S(tonumber(10,2)) S(tonumber("1 0",2)) S(tonumber("",2))
'''
import re
cases=[];cur=''
E=[]
for ln in T.strip('\n').split('\n'): E.append(ln)
# multi-line joins
out=[];i=0
while i<len(E):
    l=E[i]
    if i+1<len(E) and (l.endswith('y=f') or l.endswith('[[a') or l.endswith('o:m') or l.endswith('\\') or l.endswith('([[') or l.endswith('#[[')):
        l+='\n'+E[i+1]; i+=1
        if l.endswith('#[['): l+='\n'+E[i+1]; i+=1
        if l.endswith('#[[\n') : l+='\n'+E[i+1]; i+=1
    out.append(l); i+=1
compare(out,show=200,pre=True)
