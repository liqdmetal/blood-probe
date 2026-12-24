# gcf.py seed count : piecewise + collect vs reference; and drift check over many reps
import sys,re,random
seed,N0=sys.argv[1],int(sys.argv[2])
sys.argv=['x',seed,'0']
exec(open('gen.py').read().split('cases=[]')[0])
N=N0
Z=re.compile(rb'(?<![\w.])-0(?![\w.x])'); on=dl.norm
nm=lambda x: re.sub(rb'@ERR (?:ErrorKind\.)?(\w+)[^\n]*',rb'@ERR \1',Z.sub(b'0',x)).replace(b'\\045nan',b'nan').replace(b'-nan',b'nan')
def glob(x): return re.sub(r'(?m)^local (function )?',r'\1',x)
P0=glob(dl.PRE).replace(' local function P(',' function P(')+'\n'+glob(PRE).replace(') local function mk',') function mk').replace('end local mt = {}','end mt = {}')
cases=[]
for _ in range(N):
    g=G(); g.scopes=[[('G1','any_')]]; g.block(R.randint(4,14))
    P=P0.replace('%s',R.choice(['true','false']))
    # statements with several top-level locals on one line -> make global
    ls=[re.sub(r'(^|\n)local ',r'\1',re.sub(r'^local (function )?',r'\1',l)) for l in g.lines]
    cases.append(P+'\x01'+'\x01'.join(ls))
REFC=open('ref.lua').read()
i=REFC.index("  local f,e=loadstring(src"); j=REFC.index('  out:write("@@END')
REFG=REFC[:i]+'''  for rep=1,2 do out:write("@@REP\\n")
  if rep==2 and steps=="1" then break end
  for piece in (src.."\\1"):gmatch("([^\\1]*)\\1") do
   local f,e=loadstring(piece,"=c")
   if not f then out:write("@ERR Syntax ",(e:gsub("\\n","\\\\n")),"\\n") else setfenv(f,env)
   debug.sethook(function() debug.sethook() error("STEPS",0) end,"",20000000)
   local ok,e=real_pcall(f) debug.sethook()
   if ok then out:write("@OK\\n") else out:write("@ERR Runtime ",real_tostring(e),"\\n") end end
  end end
'''+REFC[j:]
open('refgc.lua','w').write(REFG)
def runp(exe,cs,reps):
    b=b''.join(b'%d %d\n'%(len(c),reps)+c.encode('latin-1') for c in cs)
    rc,o,e=dl.run(exe,b); r=dl.split(o)
    if rc or len(r)!=len(cs): print('CRASH?',rc,len(r),len(cs),e[:300])
    return r
bad=0;okn=0
for k in range(0,N,400):
    ch=cases[k:k+400]
    B=runp([L+'pr_luagc'],ch,2);Rf=runp([REF,L+'refgc.lua'],ch,2)
    for c,b,r in zip(ch,B,Rf):
        okn+=b.count(b'@OK')
        if nm(b)!=nm(r):
            bad+=1
            if bad<=4:
                bl,rl=nm(b).split(b'\n'),nm(r).split(b'\n'); jx=next((q for q in range(min(len(bl),len(rl))) if bl[q]!=rl[q]),-1)
                print('=== ',c.split('\x01',1)[1][:900].replace('\x01','\n--|\n'),'\n B',bl[jx-2:jx+3],'\n R',rl[jx-2:jx+3])
print('piecewise programs',N,'ok-pieces',okn,'diffs',bad)
# drift: many reps, last rep must equal rep 2 behaviour (no Limit)
B=runp([L+'pr_luagc'],cases[:60],1500)
d=0
for c,b in zip(cases[:60],B):
    r=b.split(b'@@REP\n')
    if b'Limit' in r[-1] and b'Limit' not in r[1]: d+=1; print('DRIFT',c[-300:],r[-1][:200])
print('drift programs',60,'reps',1500,'bad',d)
