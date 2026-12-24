# syntax accept/reject fuzz: token mutation of valid programs; syn.py seed count
import random,sys,re,dl
from dl import *
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
SEED=['local a,b=1,2 a,b=b,a','for i=1,3 do print(i) end','for k,v in pairs{1,2} do print(k) end','while a do break end','repeat local x=1 until x','if a then b=1 elseif c then d=2 else e=3 end','function a.b.c:d(x,...) return ... end','local function f(...) local a={...} return #a end','f{1,2;x=3,[4]=5,}','f"s":g(1)[2].x=3','a.b["c"]=function() end','return f(1),2,...','local t={f(),(f()),n=1}','x=not -a^2..b+c*d/e%f-g==h and i or j','a=b<c or b<=c or b>c or b>=c or b~=c','do local x; x=1; end','(f or g)(1)','a.b:c"x"','local s=[[x]]..[=[y]=]','x=#a+0x1F+1e5+.5+3.','return','return function(a,b) end','f()','local x','a=nil b=true c=false','do return end','a[1],a.b,c=f()','f(function() return end)','--[[c]] x=1 -- y']
TK=re.compile(r'\[=*\[.*?\]=*\]|"[^"]*"|--\[\[.*?\]\]|[A-Za-z_]\w*|0x\w+|\d*\.?\d+(?:e\d+)?\.?|\.\.\.|\.\.|==|~=|<=|>=|\S')
POOL='and break do else elseif end false for function if in local nil not or repeat return then true until while + - * / % ^ # == ~= <= >= < > = ( ) { } [ ] ; : , . .. ... a b 1 "s" 1.5 [[z]] f x'.split()
def mut():
    s=' '.join(R.choice(SEED) for _ in range(R.randint(1,2)))
    t=[x for x in TK.findall(s) if not x.startswith('--')]
    for _ in range(R.choice([1,1,1,2,2,3])):
        r=R.random(); i=R.randrange(len(t)) if t else 0
        if r<.3 and t: del t[i]
        elif r<.6: t.insert(i,R.choice(POOL))
        elif r<.8 and t: t[i]=R.choice(POOL)
        elif t: j=R.randrange(len(t)); t[i],t[j]=t[j],t[i]
    return ' '.join(t)
cases=['do local function __f(...) '+m+'\nend end' for m in (mut() for _ in range(N))]
# wrap so nothing executes; keep the raw form too
cases=[c for c in cases]
bad=0;acc=0;cat={}
for i in range(0,N,5000):
    ch=cases[i:i+5000]
    for c,b,r in zip(ch,blood(ch),ref(ch)):
        bs=b'Syntax' in b; rs=b'Syntax' in r; acc+=not rs
        if bs!=rs:
            src=c[26:-8]
            if not bs and re.search(r'(^|;|\bdo|\bthen|\belse|\brepeat|\)|end|...)\s*;',src) and re.search(r"near ';'",r.decode('latin-1')): cat['empty-stmt']=cat.get('empty-stmt',0)+1; continue
            bad+=1
            if bad<=25: print(repr(src),'\n  B',b[:120],'\n  R',r[:120])
print('syntax cases',N,'ref-accepted',acc,'mismatches',bad,cat)
