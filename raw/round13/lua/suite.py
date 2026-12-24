import re,sys,subprocess,dl
from dl import *
files=sys.argv[1:]
def compiles(s):
    p=subprocess.run([REF.replace('/lua','/luac') if 0 else REF,'-e','io.stdout:write(loadstring(io.read("*a")) and "1" or "0")'],input=s,stdout=subprocess.PIPE); return p.stdout==b'1'
tot=0
for f in files:
    src=open(L+'lua5.1-tests/%s.lua'%f,'rb').read().replace(b'\r\n',b'\n')
    if src[:1]==b'#': src=b'--'+src
    chunks=[];cur=b'';st=1;ln=0
    if f in('sort',): src=b'do local limit '+re.sub(rb'local limit',b'limit',src,1)+b' end'
    for line in src.split(b'\n'):
        ln+=1; cur+=line+b'\n'
        if line.strip()==b'' and len(cur)<3: st=ln+1;cur=b'';continue
        if compiles(cur): chunks.append((st,cur)); cur=b''; st=ln+1
    out=b'assert=nil local real=AS assert=function(v,m,...) AN=(AN or 0)+1 if not v then print("AF",CH,AN,m) end return v,m,... end string.gfind=string.gmatch table.getn=table.getn\n'
    out=b'AN=0 assert=function(v,m,...) AN=AN+1 if not v then print("AF",CH,AN) end return v,m,... end string.gfind=string.gmatch\n'
    for st,c in chunks:
        if b'collectgarbage' in c or b'gcinfo' in c: print('  skip gc',f,st); continue
        c=re.sub(rb'^local (function )?',rb'\1',c)
        if re.match(rb'[\w, ]+$',c.strip()) and not re.search(rb'^(break|return|do|end)',c): c=b';'.join(n.strip()+b'=nil' for n in c.strip().split(b','))+b'\n'
        w=b'CH=%d AN=0 do local ok,e=pcall(function(...) %s end) if not ok then print("ERR",CH,AN,(tostring(e):gsub("0x%%x+","PTR"))) end end\n'%(st,c)
        if not compiles(w): print('  skip chunk',f,st); continue
        out+=w
    B=blood([out],1000000000)[0].split(b'\n');Rf=ref([out])[0].split(b'\n')
    kb={}; kr={}
    for d,x in ((kb,B),(kr,Rf)):
        for l in x:
            m=re.match(rb'(AF|ERR)\t(\d+)\t(\d+)',l)
            if m: d.setdefault((m[1],int(m[2]),int(m[3])),l)
    print('##',f,'chunks',len(chunks),'blood-final',B[-2][:120],'ref-final',Rf[-2][:120],'nB',len(kb),'nR',len(kr))
    for k in sorted(set(kb)|set(kr)):
        if (k in kb)!=(k in kr): print('   ','B' if k in kb else 'R',(kb.get(k) or kr.get(k))[:170])
