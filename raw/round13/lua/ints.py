import os,subprocess,time,dl
from dl import *
V=['2^63','-2^63','1/0','-1/0','0/0','2^53','-2^53','2^31','-2^31','2^32','2^63-1024','-2^63+2048','2^64','1e300','-1e300','5e-324','-0.5','0','-1','36','37']
cases=[]
for v in V:
    for n in ['sub','byte','find','match','gsub','rep','len','char','upper','gmatch']:
        for a in ['"abc",v','"abc",v,v','"abc",1,v','"abc",-1,v','"abc","b",v','"abc","b","x",v','v','v,v,v']:
            if n=='rep' and v not in('-2^63','-1/0','0/0','0','-1','36'): continue
            cases.append('local v=%s print(pcall(string.%s,%s))'%(v,n,a))
    for n in ['insert','remove','concat']:
        for a in ['{1,2},v','{1,2},v,1','{1,2},"",v,v','{},"",v,v','{1,2},"",1,v']: cases.append('local v=%s print(pcall(table.%s,%s))'%(v,n,a))
    cases.append('local v=%s for k,f in pairs(math) do if type(f)=="function" then pcall(f,v) pcall(f,v,v) pcall(f,1,v) pcall(f,v,1) pcall(f,-1,v) end end print"ok"'%v)
    cases.append('local v=%s for k,f in pairs(bit) do pcall(f,v) pcall(f,v,v) pcall(f,1,v) pcall(f,v,1) pcall(f,v,v,v) end print"ok"'%v)
    cases.append('local v=%s print(pcall(select,v,1,2)) print(pcall(tonumber,"10",v)) print(pcall(unpack,{1},v)) print(pcall(unpack,{1},v,v)) print(pcall(unpack,{1},1,v)) print(pcall(next,{},v)) print(pcall(math.random,-2^63,v)) print(pcall(math.random,v,2^63))'%v)
    cases.append('local v=%s for _,c in ipairs{"d","i","u","o","x","X","c","e","E","f","g","G","s","q","5.3d","+.0f","#.0x","-20.3e","05g","#o"} do pcall(string.format,"%%"..c,v) end local t={} pcall(function() t[v]=1 return t[v],#t end) for i=1,3 do pcall(rawset,t,v,i) end print(tostring(v),#t,pcall(table.maxn,t))'%v)
    cases.append('local v=%s for i=v,v do break end for i=v,1 do break end for i=1,v,v do break end print"ok"'%v)
r=blood(cases); cr=[(c,x) for c,x in zip(cases,r) if x.startswith(b'CRASH') or b'@' not in x]
lim=[(c,x) for c,x in zip(cases,r) if b'Limit' in x]
print('extreme cases',len(cases),'crashes',len(cr),cr[:3],'limits',len(lim),[ (c[:80],x[:90]) for c,x in lim[:4]])
P={'ents':'local t={} for i=1,1e9 do t[i]=i end','smallstr':'local i=0 while true do i=i+1 local s="k"..i end','clos':'local f while true do local g=f f=function() return g end end','tbl':'local t={} for i=1,1e9 do t[i]={i} end','out':'while true do print("x") end','bigstr':'local s="x" while true do s=s..s end','cat':'local t={} for i=1,200 do t[i]=("x"):rep(200000)..i end print(#table.concat(t))','gm':'while true do ("a"):gmatch("b") end','src':'x="'+'a'*60000000+'"','toks':'x=1 '*1500000,'consts':';'.join('x%d=%d'%(i,i) for i in range(600000))}
for n,s in P.items():
    for steps in (10**9-1,):
        open('in.bin','wb').write(pack([s],steps)); t=time.time()
        p=subprocess.run(['/usr/bin/env','python3','-c','import resource,subprocess;p=subprocess.run(["./pr_lua"],stdin=open("in.bin","rb"),stdout=subprocess.PIPE);print(p.returncode,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//1024,"MB",p.stdout[-80:])'],stdout=subprocess.PIPE)
        print(n,'%.1fs'%(time.time()-t),p.stdout.decode().strip())
