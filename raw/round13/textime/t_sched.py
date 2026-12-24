import random,sys
from tl import *
M=2**64-1
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 8)
sat=lambda x:min(x,M)
def mix(s,i):
    z=(s+(i+1)*0x9E3779B97F4A7C15)&M
    z=((z^(z>>30))*0xBF58476D1CE4E5B9)&M;z=((z^(z>>27))*0x94D049BB133111EB)&M
    return z^(z>>31)
F=[1,1]
while F[-1]<=M:F.append(F[-1]+F[-2])
import copy
class N:
    # reference semantics written from the combinator docs; each node keeps its own state, copied for rollback
    def __init__(s,k,*a):s.k=k;s.a=a;s.fresh()
    def fresh(s):
        s.st=None
        for c in s.a:
            if isinstance(c,N):c.fresh()
    def rpn(s):
        ks=[c.rpn() for c in s.a if isinstance(c,N)];ps=[str(c) for c in s.a if not isinstance(c,N)]
        return ','.join(ks+[':'.join([s.k]+ps)])
    def nodes(s):return 1+(1 if s.k=='with' else 0)+sum(c.nodes() for c in s.a if isinstance(c,N))
    def save(s):return (copy.copy(s.st),[c.save() for c in s.a if isinstance(c,N)])
    def load(s,v):
        s.st=v[0]
        for c,x in zip([c for c in s.a if isinstance(c,N)],v[1]):c.load(x)
    # returns delay or None (done). step/origin are relative to this node. hint None or int
    def ev(s,now,org,step,cap,hint,D):
        k=s.k;a=s.a;H=lambda d:d if hint is None else max(d,hint)
        if k=='never':return None
        if k=='forever':return H(0)
        if k=='recurs':return H(0) if step<a[0] else None
        if k=='spaced':return H(a[0])
        if k=='fixed':
            I=a[0]
            if I==0:return H(0)
            t=s.st if s.st is not None else sat(org+I)
            if now<t:s.st=sat(t+I);return H(t-now)
            s.st=sat(t+sat(((now-t)//I+1)*I));return H(0)
        if k=='windowed':return H(a[0]-(now-org)%a[0]) if a[0] else H(0)
        if k=='linear':return H(sat(a[0]*(step+1)))
        if k=='exp':return H(sat(a[0]<<min(step,70)))
        if k=='ratio':
            s.st=a[0] if s.st is None else sat(s.st*a[1]//a[2]);return H(s.st)
        if k=='fib':return H(sat(a[0]*F[min(step,len(F)-1)]))
        c=a[0]
        if k=='cap':
            r=c.ev(now,org,step,min(cap,a[1]),hint,D);return r if r is None else min(r,a[1])
        if k=='min':
            r=c.ev(now,org,step,cap,hint,D);return r if r is None else max(r,a[1])
        if k=='maxel':
            r=c.ev(now,org,step,cap,hint,D);return None if r is None or (now-org)+r>a[1] else r
        if k=='jit':
            r=c.ev(now,org,step,cap,None,D)
            if r is None:return None
            w=D();S=lambda lo,hi:lo if lo>=hi else lo+((hi-lo+1)*w>>64)
            m=a[1]
            if m==0:o=S(0,r)
            elif m==1:o=S(r//2,r)
            elif m==3:o=S(sat(r*a[2]//10000),sat(r*a[3]//10000))
            else:
                p=r if s.st is None else s.st;o=min(cap,S(r,max(r,sat(p*3))));s.st=o
            return H(o)
        if k=='reset':
            if s.st is None:c.fresh();s.st=(org,step,now)
            elif now-s.st[2]>=a[1]:c.fresh();s.st=(now,step,now)
            else:s.st=(s.st[0],s.st[1],now)
            return c.ev(now,s.st[0],step-s.st[1],cap,hint,D)
        if k=='with':
            r=c.ev(now,org,step,cap,None,D);return None if r is None or step>=a[1] else H(r)
        b=a[1]
        if k=='inter':
            r=c.ev(now,org,step,cap,None,D)
            if r is None:return None
            q=b.ev(now,org,step,cap,None,D);return None if q is None else H(max(r,q))
        if k=='union':
            m=s.st or 0;R=[None,None]
            for i,x in enumerate((c,b)):
                if m>>i&1:continue
                v=x.save();R[i]=x.ev(now,org,step,cap,None,D)
                if R[i] is None:x.load(v);m|=1<<i
            if m==3:return None
            s.st=m;return H(min(x for x in R if x is not None))
        if k=='then':
            if s.st is None:
                v=c.save();r=c.ev(now,org,step,cap,hint,D)
                if r is not None:return r
                c.load(v);s.st=(now,step)
            return b.ev(now,s.st[0],step-s.st[1],cap,hint,D)
def big():return random.choice([0,1,2,3,7,10,100,10**9,random.randrange(1000),random.randrange(1000),random.getrandbits(random.randint(1,64)),M])
sm=lambda:random.choice([0,1,2,3,5,random.randrange(300),random.randrange(300),big()])
def gen(d):
    if d<=0 or random.random()<.12:
        k=random.choice(['never','forever','recurs','recurs','spaced','fixed','windowed','linear','exp','ratio','fib'])
        if k in('never','forever'):return N(k)
        if k=='recurs':return N(k,random.randint(0,5))
        if k=='ratio':return N(k,sm(),random.choice([1,3,2,big()]),random.choice([1,2,7,big() or 1]))
        return N(k,sm())
    k=random.choice(['cap','min','maxel','jit','reset','with','inter','union','union','then','then','jit'])
    if k in('inter','union','then'):return N(k,gen(d-1),gen(d-1))
    if k=='with':return N(k,gen(d-1),random.randint(0,6))
    if k=='jit':
        m=random.randint(0,3);x=sorted(random.choice([0,5000,10000,20000,random.randint(0,20000)]) for _ in '12');return N(k,gen(d-1),m,*(x if m==3 else (0,0)))
    return N(k,gen(d-1),sm())
r=Rep('schedule driver vs model',6);L=[];W=[];ns=0;hist={}
for _ in range(int(sys.argv[2]) if len(sys.argv)>2 else 30000):
    while 1:
        t=gen(random.randint(0,5))
        if t.nodes()<=20:break
    s0=random.choice([None,0,1000,random.getrandbits(60)]);now=s0 or random.randrange(5000);l=['sched','-' if s0 is None else str(s0),t.rpn()];w=[];t.fresh();org=s0;step=0;last=s0
    for _ in range(random.randint(1,14)):
        e=random.choice([0,M,random.getrandbits(64),random.getrandbits(64)]);h_=None if random.random()<.7 else sm()
        l.append('%d:%d:%s'%(now,e,'-' if h_ is None else h_))
        if org is None:org=now;last=now
        eff=max(last,now);last=eff;c=[0]
        def D():
            c[0]+=1;return e if c[0]==1 else mix(e,c[0]-2)
        v=t.save();x=t.ev(eff,org,step,M,h_,D);ns+=1
        if x is None:t.load(v);w.append('D')
        else:w.append('%d:%d:%d'%(x,sat(eff+x),step));step+=1
        hist[x is None]=hist.get(x is None,0)+1
        now=random.choice([now,sat(eff+(x or 0)),sat(eff+(x or 0)),eff+random.randrange(400),max(0,eff-random.randrange(50))])
        if now>=M:now=M-1
    L.append(' '.join(l));W.append(w)
sk=0
for l,w,x in zip(L,W,run(L,exe='pr_tp')):
    if x=='ERR':sk+=1;continue
    g=x.split()[3:];r.ck(g==w,l,'got',g,'want',w)
r.done();print('steps',ns,'too-large',sk,'done/continue',hist)
