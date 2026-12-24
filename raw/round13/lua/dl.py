import subprocess,sys,re,os
L='/home/a3090/blood-r13/lanes/lua/'
REF=L+'reflua/src/lua'
PRE=r'''local function S(...) local n=select('#',...) local t={} for i=1,n do local v=select(i,...) local ty=type(v) if ty=='string' then t[i]='s:'..v:gsub('[^%w ]',function(c) return string.format('\\%03d',c:byte()) end) elseif ty=='number' then if v~=v then t[i]='n:nan' else t[i]='n:'..string.format('%.15g',v) end elseif ty=='nil' or ty=='boolean' then t[i]=tostring(v) else t[i]=ty end end print(table.concat(t,' ')) end
local function P(f,...) local r={pcall(f,...)} if r[1] then S(unpack(r,2,8)) else if type(r[2])=='string' then print('E') else print('Eobj',type(r[2])) end end end
'''.replace('\n',' ')
def pack(cases,steps=10000000):
    b=b''
    for c in cases:
        if isinstance(c,str): c=c.encode('latin-1')
        b+=b'%d %d\n'%(len(c),steps)+c
    return b
def run(cmd,data,timeout=250):
    p=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
    return p.returncode,p.stdout,p.stderr
def split(o): return o.split(b'@@END\n')[:-1]
def blood(cases,steps=10000000,exe=L+'pr_lua'):
    rc,o,e=run([exe],pack(cases,steps)); r=split(o)
    if rc!=0 or len(r)!=len(cases):
        if len(cases)==1: return [b'CRASH rc=%d %s'%(rc,e[:600])]
        m=len(cases)//2
        return blood(cases[:m],steps,exe)+blood(cases[m:],steps,exe)
    return r
def ref(cases,exe=REF):
    rc,o,e=run([exe,L+'ref.lua'],pack(cases)); r=split(o)
    if rc!=0 or len(r)!=len(cases):
        if len(cases)==1: return [b'REFCRASH rc=%d %s'%(rc,e[:300])]
        m=len(cases)//2
        return ref(cases[:m],exe)+ref(cases[m:],exe)
    return r
def norm(x,keep=False):
    # error text not compared; only kind
    x=re.sub(rb'@ERR (?:ErrorKind\.)?(\w+).*',rb'@ERR \1',x,flags=re.S)
    return x.replace(b'-nan',b'nan')
def compare(cases,show=40,pre=False,verbose=False,refexe=REF):
    full=[(PRE+c if pre else c) for c in cases]
    B=blood(full);R=ref(full,refexe);n=0
    for c,b,r in zip(cases,B,R):
        if verbose or norm(b)!=norm(r):
            n+=1
            if n<=show:
                print('---',c if len(c)<700 else c[:700]);print(' B:',b[:500]);print(' R:',r[:500])
    print('cases',len(cases),'diffs',n);return n

def ddmin(src,pred):
    ls=src.split('\n'); ch=True
    while ch:
        ch=False
        for sz in (8,4,2,1):
            i=0
            while i<len(ls):
                t=ls[:i]+ls[i+sz:]
                if pred('\n'.join(t)): ls=t; ch=True
                else: i+=sz
    return '\n'.join(ls)
def differs(src):
    b,r=norm(blood([src])[0]),norm(ref([src])[0])
    return b!=r and b'Syntax' not in b+r
