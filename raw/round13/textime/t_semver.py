import random,re
from tl import *
random.seed(4)
ID=r'(?:0|[1-9]\d*|\d*[A-Za-z-][0-9A-Za-z-]*)';N=r'(?:0|[1-9]\d*)'
VR=re.compile(rf'({N})\.({N})\.({N})(?:-({ID}(?:\.{ID})*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?',re.A)
def pk(p):
    if not p:return (1,)
    return (0,[(0,int(x),'') if x.isdigit() else (1,0,x) for x in p.split('.')])
def pv(s):
    m=VR.fullmatch(s)
    if not m or any(int(x)>=2**64 for x in m.groups()[:3]):return None
    return int(m[1]),int(m[2]),int(m[3]),m[4] or ''
CR=re.compile(rf'(=|>=|>|<=|<|~|\^)? *({N})(?:\.(?:({N})(?:\.(?:({N})(?:-({ID}(?:\.{ID})*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?|([*xX])))?|([*xX])(\.[*xX])?))?',re.A)
def pr(s):
    s2=s.strip(' ')
    if s2 in('*','x','X'):return []
    out=[]
    for c in s.split(','):
        c=c.strip(' ');m=CR.fullmatch(c)
        if not m:return None
        op=m[1] or ('W' if m[6] or m[7] else '^')
        nums=[None if x is None else int(x) for x in m.groups()[1:4]]
        if any(x is not None and x>=2**64 for x in nums):return None
        out.append((op,*nums,m[5] or ''))
    return out if len(out)<=32 else None
def mt(c,v):
    op,a,b,p,pre=c;A,B,P,vp=v;k=pk(vp);q=pk(pre)
    if op in('=','W'):return A==a and b in(None,B) and p in(None,P) and vp==pre
    def gt():
        if A!=a:return A>a
        if b is None:return False
        if B!=b:return B>b
        if p is None:return False
        if P!=p:return P>p
        return k>q
    def lt():
        if A!=a:return A<a
        if b is None:return False
        if B!=b:return B<b
        if p is None:return False
        if P!=p:return P<p
        return k<q
    ex=A==a and b in(None,B) and p in(None,P) and vp==pre
    if op=='>':return gt()
    if op=='>=':return ex or gt()
    if op=='<':return lt()
    if op=='<=':return ex or lt()
    if op=='~':
        if A!=a or b not in(None,B):return False
        if p is not None and P!=p:return P>p
        return k>=q
    if A!=a:return False
    if b is None:return True
    if p is None:return B>=b if a>0 else B==b
    if a>0:
        if B!=b:return B>b
        if P!=p:return P>p
    elif b>0:
        if B!=b:return False
        if P!=p:return P>p
    elif B!=b or P!=p:return False
    return k>=q
def match(R,v):
    if not all(mt(c,v) for c in R):return False
    if not v[3]:return True
    return any(c[1:4]==v[:3] and c[4] for c in R)
n=lambda:random.choice(['0','0','1','1','2','3','10','18446744073709551615','18446744073709551616','01']) if random.random()<.1 else random.choice('0012')
pre=lambda:random.choice(['alpha','1','0','alpha.1','alpha.2','beta','2','10','-','a-b','01','rc.1.x','99999999999999999999','alpha.','A']) if random.random()<.9 else ''
def ver():
    s=n()+'.'+n()+'.'+n()
    if random.random()<.4:s+='-'+pre()
    if random.random()<.1:s+='+'+random.choice(['b','001','a.b','','a..b'])
    return s
def comp():
    s=random.choice(['','','=','>','>=','<','<=','~','^','^','~','==','v']) if random.random()<.95 else ' '
    s+=random.choice(['','','','','  '])
    k=random.random()
    if k<.55:s+=ver()
    elif k<.7:s+=n()+'.'+n()
    elif k<.8:s+=n()
    elif k<.85:s+=n()+'.'+random.choice('*xX')
    elif k<.9:s+=n()+'.'+n()+'.'+random.choice('*xX')
    elif k<.93:s+=n()+'.*.*'
    elif k<.95:s+='*'
    else:s+=random.choice(['1.*.1','1.x-a','1.2-a','1.','.1','','1.2.3 4','1.2.*-a','1.2.*+b','1+b','\t1','x.1'])
    return s
Q=[]
for _ in range(30000):
    q=random.choice([',',', ',' , ',' ']if random.random()<.1 else [',',', ']).join(comp() for _ in range(random.choice([1,1,1,2,2,3,4])))
    if random.random()<.03:q=','.join(['>=0']*random.randint(30,34))
    if random.random()<.05:q=' '+q+random.choice([' ',','])
    Q.append((q,[ver() for _ in range(12)]))
r=Rep('semver req parse');r2=Rep('semver req match');r3=Rep('req show roundtrip');acc=0
for (q,vs),x in zip(Q,run(['req %s %s'%(h(q),' '.join(map(h,vs))) for q,vs in Q],exe='pr_tp')):
    R=pr(q);r.ck((R is None)==(x[:3]=='ERR'),repr(q),R,x)
    if R is None or x[:3]=='ERR':continue
    acc+=1;f=x.split();r3.ck(f[2]=='true' and pr(us(f[1]))==R,repr(q),us(f[1]),R)
    for v,g in zip(vs,f[3]):
        p=pv(v);w='E' if p is None else '1' if match(R,p) else '0';r2.ck(g==w,repr(q),v,g,w)
r.done();r2.done();r3.done();print('accepted',acc)
