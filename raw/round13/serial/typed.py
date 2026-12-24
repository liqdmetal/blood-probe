import sys,random,struct,json,re,numpy as np
from h import *
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
class Bad(Exception): pass
class R(str): pass
def num(s): return ('N',s)
def I(b,s):
    n=(lambda v:(isinstance(v,tuple) and v[0]=='N' and re.match(r'-?\d+$',v[1]) and (-(1<<b-1)<=int(v[1])<(1<<b-1) if s else 0<=int(v[1])<1<<b and v[1][0]!='-')))
    def f(v):
        if not n(v): raise Bad
        return int(v[1])
    return f
def S(v):
    if not isinstance(v,str): raise Bad
    return re.sub('[\ud800-\udfff]','\ufffd',v)
def FF(v):
    if not(isinstance(v,tuple) and v[0]=='N'): raise Bad
    f=float(v[1])
    if abs(f)==float('inf'): raise Bad
    return f
def F3(v):
    f=FF(v)
    if abs(f)>=3.4028235677973366e38: raise Bad
    return float(np.float32(f))
def B_(v):
    if not isinstance(v,bool): raise Bad
    return v
def O(t): return lambda v:None if v is None else t(v)
def V(t):
    def f(v):
        if not isinstance(v,list): raise Bad
        return [t(x) for x in v]
    return f
class Ob:
    def __init__(s,p): s.p=p
def M(t):
    def f(v):
        if not isinstance(v,Ob): raise Bad
        return dict([(S(k),t(x)) for k,x in v.p])
    return f
REQ=object()
def St(fs):
    def f(v):
        if not isinstance(v,Ob): raise Bad
        o={}
        for k,x in v.p:
            k=S(k)
            if k in fs:
                if k in o: raise Bad
                o[k]=fs[k][0]()(x)
        r={}
        for k,(t,d) in fs.items():
            if k in o: r[k]=o[k]
            elif d is REQ: raise Bad
            else: r[k]=d
        return r
    return f
Sub=St({'id':(lambda:I(8,0),REQ),'name':(lambda:S,'dflt'),'kids':(lambda:V(Sub),[])})
PairS=St({'x':(lambda:I(32,1),REQ),'y':(lambda:O(S),None)})
class Dunno(Exception): pass
def K(v):
    if isinstance(v,str):
        if v in('Red','Green'): return v
        raise Bad
    if isinstance(v,Ob):
        if len(v.p)==1:
            k,x=v.p[0]
            if k=='Pair': return {'Pair':PairS(x)}
        if any(k in('Red','Green') for k,_ in v.p): raise Dunno
    raise Bad
Rec=St({'a':(lambda:I(32,1),REQ),'b':(lambda:S,REQ),'c':(lambda:V(FF),REQ),'d':(lambda:O(B_),None),'e':(lambda:M(I(64,1)),REQ),'f':(lambda:O(Sub),None),'g':(lambda:V(K),REQ),'h':(lambda:I(64,1),7),'i':(lambda:I(16,0),3),'j':(lambda:F3,1.5),'k':(lambda:I(8,1),1)})
nums=['0','-0','1','-1','127','128','-128','-129','255','256','65535','65536','2147483647','2147483648','-2147483648','-2147483649','9223372036854775807','9223372036854775808','-9223372036854775808','-9223372036854775809','1.0','1e2','0.1','1E400','3.4028235e38','3.4028236e38','16777217','1.17549435e-38','1e-46','5e-324']
sm=lambda:str(random.randint(-5,100))
def sg(): return random.choice(['""','"a"','"\\u00e9"','"\\ud83d\\ude00"','"\\ud800"','"é\\n\\""','"'+'z'*random.randint(0,40)+'"'])
def any_(): return random.choice([lambda:random.choice(nums),sg,lambda:'null',lambda:'true',lambda:'[]',lambda:'{}',lambda:'[1,"a"]',lambda:'{"id":1}',lambda:'"Red"'])()
def ws(): return random.choice(['']*6+[' ','\n  ','\t','\r\n'])
E_=lambda s:s if random.random()>.004 else any_()
def lst(f,n=4): return '['+','.join(ws()+E_(f())+ws() for _ in range(random.randint(0,n)))+']'
def obj(p):
    random.random()<.3 and random.shuffle(p)
    def q(k):
        if random.random()<.05 and k: i=random.randrange(len(k)); k=k[:i]+'\\u%04x'%ord(k[i])+k[i+1:]
        return '"'+k+'"'
    return '{'+','.join(ws()+q(k)+ws()+':'+ws()+E_(v)+ws() for k,v in p)+'}'
def opt(p,f,k): 
    if random.random()<p: return [(k,f())]
    return []
def sub(d=2):
    p=[('id',str(random.choice([0,1,255,random.randint(0,255)])))]+opt(.5,sg,'name')+opt(.4 if d else 0,lambda:lst(lambda:sub(d-1),3),'kids')
    return obj(p)
def kind(): return random.choice(['"Red"','"Green"',obj([('Pair',obj([('x',sm())]+opt(.5,lambda:random.choice([sg(),'null']),'y')))])])
def rec():
    p=[('a',random.choice([sm(),'2147483647','-2147483648'])),('b',sg()),('c',lst(lambda:random.choice([x for x in nums if x!='1E400']))),('e','{'+','.join(sg()+':'+random.choice([sm(),'9223372036854775807']) for _ in range(random.randint(0,4)))+'}'),('g',lst(kind))]
    p+=opt(.5,lambda:random.choice(['true','false','null']),'d')+opt(.5,lambda:random.choice(['null',sub(),sub()]),'f')+opt(.3,lambda:random.choice([sm(),'-9223372036854775808']),'h')+opt(.3,lambda:random.choice(['0','65535']),'i')+opt(.4,lambda:random.choice([x for x in nums if x!='1E400' and x!='3.4028236e38']),'j')+opt(.3,lambda:random.choice(['127','-128','-0']),'k')+opt(.3,any_,'zz')+opt(.1,any_,'zz')
    r=random.random()
    if r<.04: p.pop(random.randrange(len(p)))
    elif r<.08: p.append(random.choice(p))
    elif r<.2: i=random.randrange(len(p)); p[i]=(p[i][0],any_())
    return ws()+obj(p)+ws()
cs=[rec() for _ in range(N)]
for i in range(N):
    if random.random()<.1: s=cs[i]; j=random.randrange(len(s)); cs[i]=s[:j]+random.choice(['',',','}',']','"','1','\x01'])+s[j+random.randint(0,2):]
def rd(o): return json.loads(o)
def cl(x): 
    if isinstance(x,float): return struct.pack('<d',x)
    if isinstance(x,list): return [cl(y) for y in x]
    if isinstance(x,dict): return {k:cl(v) for k,v in x.items()}
    return x
def tofl(x,k=None):
    if k=='c': return [struct.pack('<d',float(v)) for v in x]
    if k=='j': return struct.pack('<f',np.float32(float(x)))
    if isinstance(x,dict): return {a:(tofl(v,a) if k is None else v) for a,v in x.items()}
    return x
bad=0;okn=0;dn=0
def b0(x): raise ValueError
for s,o in zip(cs,run([('qt',0,s.encode()) for s in cs])):
    try: v=json.loads(s,parse_int=num,parse_float=num,parse_constant=b0,object_pairs_hook=Ob); w=Rec(v)
    except Dunno: dn+=1; continue
    except (ValueError,Bad): w=None
    ps=o.decode().split('\x01'); okn+=w is not None
    p0=ps[0].split('\n',1); outs=[p0[0]]+([p0[1]] if len(p0)>1 and not p0[0].startswith('ERR') else [])+ps[1:]
    for i,x in enumerate(outs):
        if x.startswith('ERR'): g=None
        else: g=json.loads(x)
        if (g is None)!=(w is None) or (g is not None and tofl(g)!=tofl(w)):
            bad+=1; bad<9 and print('BAD',i,repr(s),'\n  got',x[:400],'\n  want',str(w)[:400]); break
print('typed',N,'ok',okn,'dunno',dn,'bad',bad)
# simd edges
bad=0;C=[]
for n in list(range(0,70))+[95,96,97,127,128,129,130,200]:
    for sp in ('"','\\','\x1f','\n','é','😀','\x7f','\udc80','\ufeff','\xc2'):
        for p in {0,n//2,n-1,n} if n else {0}:
            if p<0: continue
            C.append('a'*p+sp+'b'*(n-p))
enc=lambda s:b''.join(b'\xc2' if c=='\xc2' else c.encode('utf-8','surrogateescape') for c in s)
T=[]
for s in C:
    raw=enc(s); T.append((s,b'"'+raw+b'"'))
for m in('jv','jd','jD','jc','jp','jy'):
    for (s,b),o in zip(T,run([(m,0,b) for _,b in T])):
        try: w=json.loads(b.decode())
        except Exception: w=None
        g=None if b'ERR' in o else json.loads(o)
        if g!=w: bad+=1; bad<9 and print(m,b,o[:100],w)
print('simd json',len(T)*6,bad); bad=0
E2=[enc(s) for s in C]
def u8(b):
    try: return b.decode()
    except: return None
for (m,mk,un) in (('mv',lambda b:b'\xda'+struct.pack('>H',len(b))+b,None),('cv',lambda b:b'\x79'+struct.pack('>H',len(b))+b,None),('xs',lambda b:b'<a>'+b+b'</a>',None),('ye',lambda b:b'"'+b.replace(b'\\',b'\\\\').replace(b'"',b'\\"')+b'"',None),('ye',lambda b:b"'"+b+b"'",None)):
    for b,o in zip(E2,run([(m,100000,mk(b)) for b in E2])):
        s=u8(b); g=not(b'ERR' in o)
        w=s is not None
        if m=='xs' and s is not None: w='\x1f' not in s
        if m=='ye' and s is not None: w='\x1f' not in s and True
        if m=='ye' and s and '\x7f' in s: continue
        if g!=w or (g and m in('mv','cv') and not o.endswith(b)): bad+=1; bad<9 and print(m,b,o[:200],w)
print('simd other',len(E2)*5,bad)
