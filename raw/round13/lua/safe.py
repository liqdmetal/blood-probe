# sandbox probes: each run in its own process with time + rss
import sys,time,subprocess,resource,os
from dl import *
def one(src,steps=10000000,to=120):
    t=time.time()
    try:
        p=subprocess.Popen([L+'pr_lua'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        import threading
        o,e=p.communicate(pack([src],steps),timeout=to)
        rc=p.returncode
    except subprocess.TimeoutExpired:
        p.kill(); o,e=p.communicate(); rc='TIMEOUT'
    return rc,time.time()-t,o,e
P=[
('spin','while true do end'),
('pcallspin','while true do pcall(function() while true do end end) end'),
('num1e6','local s=("1"):rep(1000000) local n=0 while true do n=n+tonumber(s) end'),
('num1e6b','local s="0."..("1"):rep(1000000) local n=0 while true do n=n+tonumber(s) end'),
('num1e4','local s=("1"):rep(10000) local n=0 while true do n=n+tonumber(s) end'),
('num800','local s=("1"):rep(800).."e-1000" local n=0 while true do n=n+tonumber(s) end'),
('numhalf','local s="9007199254740993"..("0"):rep(700).."1e-700" local n=0 while true do n=n+tonumber(s) end'),
('exp','print(tonumber("1e99999999999999999999"),tonumber("1e-99999999999999999999"),tonumber("0e99999999999999999999"),tonumber("1e2147483648"),tonumber("1e9223372036854775807"))'),
('fmt14','local x=1.234e300 while true do local s=x.."" x=x*0.999999 end'),
('fmtsub','local x=5e-320 while true do local s=string.format("%.14g",x) end'),
('fmt768','while true do local s=string.format("%.767g",5e-324) end'),
('fmt768e','local x=1.7e-308 while true do local s=string.format("%.800e",x) end'),
('fmtf','while true do local s=string.format("%.300f",1.7e308) end'),
('fmt1e5','while true do local s=string.format("%.100000f",0.1) end'),
('lower','local s=("aB"):rep(1000000) while true do s:lower() end'),
('rev','local s=("aB"):rep(1000000) while true do s:reverse() end'),
('sub','local s=("aB"):rep(1000000) while true do s:sub(2) end'),
('cmp','local s=("aB"):rep(1000000) local a,b=s.."a",s.."b" while true do local x=a<b end'),
('findfail','local s=("a"):rep(100000) while true do s:find(".-.-.-b") end'),
('gsubcap','local s=("a"):rep(100000) while true do s:gsub("(a)","%1%1") end'),
('backref','local s=("a"):rep(100000) while true do s:find("(a*)%1b") end'),
('printbad','local s=("\\255"):rep(100000) while true do print(s) end'),
('conc','local s="" while true do s=s.."x" end'),
('tabgrow','local t={} local i=0 while true do i=i+1 t[i]=i end'),
('tabtomb','local t={} local i=0 while true do i=i+1 t[i]=i t[i-1]=nil end'),
('tabtomb2','local t={} for i=1,1000 do t[i]=i end local i=1000 while true do i=i+1 t[i]=i t[i-900]=nil end'),
('nexttomb','local t={} for i=1,60000 do t[i]=i end for i=1,59999 do t[i]=nil end while true do next(t) end'),
('tables','local t while true do t={t} end'),
('pcalltables','while true do pcall(function() local t while true do t={t} end end) end'),
('closures','local f while true do local g=f f=function() return g end end'),
('rec','local function f() return 1+f() end f()'),
('recp','local function f() pcall(f) end f() print"after"'),
('recp2','local function f() local ok,e=pcall(f) print(ok,e) end f() print"after"'),
('recmeta','local t=setmetatable({},{}) getmetatable(t).__index=function(t,k) return t[k.."x"] end print(pcall(function() return t.a end))'),
('rects','local t=setmetatable({},{}) getmetatable(t).__tostring=function(t) return tostring(t) end print(pcall(tostring,t))'),
('recgsub','local function f(s) return (s:gsub(".",f)) end print(pcall(f,"abc"))'),
('recsort','local function c(a,b) table.sort({3,2,1},c) return a<b end print(pcall(table.sort,{3,2,1},c))'),
('recxp','local function h(e) error(e) end while true do xpcall(function() error"x" end,h) end'),
('callself','local t={} setmetatable(t,{__call=t}) print(pcall(t))'),
('idxloop','local t=setmetatable({},{}) getmetatable(t).__index=t print(pcall(function() return t.x end)) print(pcall(function() getmetatable(t).__newindex=t t.x=1 end))'),
('cyc','local t={} t.t=t return t'),
('deep','local t={} for i=1,600 do t={t} end return t'),
('deep5','local t={} for i=1,500 do t={t} end return t'),
('dag','local t={1} for i=1,200 do t={t,t} end return t'),
('parens','return '+'('*150+'1'+')'*150),
('parens2','return '+'('*100000+'1'+')'*100000),
('unop','return '+'-  '*100000+'1'),
('nots','return '+'not '*150+'1'),
('blocks','do '*100000+'end '*100000),
('tabs','return '+'{'*100000+'}'*100000),
('funcs','return '+'function() return '*100000+'1'+' end'*100000),
('concats','return '+'"a"..'*100000+'"a"'),
('concat150','return '+'"a"..'*150+'"a"'),
('adds','return '+'1+'*100000+'1'),
('elseif','local x=5 if x==1 then '+' '.join('elseif x==%d then '%i for i in range(20000))+' end'),
('calls','local f f=function() return f end return f'+'()'*100000),
('locals',';'.join('local a%d=%d'%(i,i) for i in range(2000))),
('unpackbig','print(pcall(unpack,{},1,1e18)) print(pcall(unpack,{},-1e18,1e18)) print(pcall(unpack,{},-2^63,-2^63)) print(select("#",unpack({},2^63-1024,2^63)))'),
('ints','local M=2^63 for _,v in ipairs{M,-M,1/0,-1/0,0/0,2^53,-2^53,2^31,-2^31,2^32} do for _,n in ipairs{"sub","byte","rep","find","match","gsub","format"} do local f=string[n] pcall(f,"abc",v) pcall(f,"abc",v,v) pcall(f,"abc",1,v) pcall(f,"abc","b",v) pcall(f,"abc","b","x",v) end for _,n in ipairs{"insert","remove","concat"} do pcall(table[n],{1,2},v) pcall(table[n],{1,2},v,1) pcall(table[n],{1,2},"",v,v) pcall(table[n],{},"",v,v) end for k,f in pairs(math) do if type(f)=="function" then pcall(f,v) pcall(f,v,v) pcall(f,1,v) pcall(f,v,1) end end for k,f in pairs(bit) do pcall(f,v) pcall(f,v,v) pcall(f,1,v) pcall(f,v,1) end pcall(select,v,1,2) pcall(tonumber,"10",v) pcall(string.char,v) string.format("%d %x %o %u %c %e %g %f",v,v,v,v,v,v,v,v) pcall(math.random,-M,v) pcall(math.random,v,M) pcall(next,{},v) local t={} pcall(function() t[v]=1 return t[v],#t end) end print"done"'),
('ipmax','local f,s,c=ipairs({}) print(f(s,2^63)) print(f(s,-2^63)) print(f(s,1.5))'),
('gsubmax','print(("a"):rep(100):gsub("a?","x",2^63))'),
('for','for i=1,1/0 do end'),
('forz','for i=1,2,0 do end'),
('forprec','for i=2^53,2^53+4 do end'),
]
sel=sys.argv[1:]
for n,s in P:
    if sel and n not in sel: continue
    rc,t,o,e=one(s)
    ru=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    out=o[:200] if len(o)<4000 else o[:80]+b'...'+o[-120:]
    print('%-10s rc=%s %.2fs maxrss<=%dMB %r %r'%(n,rc,t,ru//1024,out,e[:200])); sys.stdout.flush()
