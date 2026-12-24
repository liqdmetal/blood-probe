import random,sys,collections
from fractions import Fraction as F
from math import ceil,floor,gcd
from cm import *
M=2**64-1
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
st=collections.Counter()
class Lim:
    def __init__(s,n,d,b):
        s.set(n,d,b);s.t=0;s.debt=F(0);s.ev=0;s.used=0;s.gen=0;s.gone=False
    def set(s,n,d,b):
        s.unl=d==0;s.zero=d!=0 and n==0;s.n,s.d,s.b=n,d,b
        s.per=F(d,n) if n else None
        if n: s.bt=b*s.per
    def cur(s,now): return max(F(0),s.debt-max(0,now-s.t))
    def check(s,now,w):
        if w==0 or s.unl: return 'A'
        if s.zero:
            if w>s.b-s.debt: return 'X'
            s.debt+=w;s.t=max(s.t,now);s.ev=max(s.ev,now);s.used=1;return 'A'
        if w>s.b: return 'X'
        n=s.cur(now)+w*s.per
        if n<=s.bt: s.debt=n;s.t=max(s.t,now);s.ev=max(s.ev,now);s.used=1;return 'A'
        return f'D{min(M,ceil(n-s.bt))}'
    def reserve(s,now,w,mw):
        if w==0 or s.unl: return f'R{now},0,{now}',('noop',)
        if s.zero:
            r=s.check(now,w)
            return (f'R{now},0,{now}',('z',w,now,s.gen)) if r=='A' else ('X',None)
        if w>s.b: return 'X',None
        n=s.cur(now)+w*s.per;wt=max(0,ceil(n-s.bt))
        if wt>mw: return f'D{min(wt,M)}',None
        s.t=max(s.t,now);s.debt=n;s.used=1;e=s.t+wt;s.ev=max(s.ev,e)
        return f'R{s.t},{wt},{min(M,e)}',('r',w*s.per,e,s.gen,(s.n,s.d))
    def cancel(s,now,r,g=True):
        if r[0]=='noop' or s.unl: return
        if g and r[3]!=s.gen: return
        if now>min(M,r[2]): return
        if r[0]=='z':
            if s.zero: s.debt=max(0,s.debt-r[1])
            return
        if s.zero or r[4]!=(s.n,s.d): return
        c=s.cur(now);s.t=max(s.t,now)
        restore=max(F(0),r[1]-max(0,s.ev-r[2]));latest=s.ev==r[2]
        s.debt=max(F(0),c-restore)
        if latest: s.ev=s.t+max(0,ceil(s.debt-s.bt))
    def avail(s,now):
        if s.unl: return M
        if s.zero: return max(0,s.b-s.debt)
        return max(0,floor((s.bt-s.cur(now))/s.per))
    def conf(s,now,n,d,b):
        g=gcd(n,d) or 1
        if d: n,d=(n//g,d//g) if n else (0,1)
        if (n,d,b)==(s.n,s.d,s.b): return
        o=(s.n,s.d)
        if (n,d)!=o and s.used: s.gen+=1
        if d==0: s.set(n,d,b);s.t=0;s.debt=F(0);s.ev=0;return
        e=max(now,s.t)
        if s.unl: s.set(n,d,b);s.t=s.ev=e;s.debt=F(0);return
        if n==0: a=min(s.avail(e),b);s.set(n,d,b);s.t=s.ev=e;s.debt=b-a;return
        if s.zero: a=min(max(0,s.b-s.debt),b);s.set(n,d,b);s.t=s.ev=e;s.debt=(b-a)*s.per;return
        c=s.cur(e);tok=(s.bt-c)/s.per
        same=(n,d)==o
        nt=abs(tok)*F(d,n)
        if not same: nt=F(floor(nt*n),n)   # documented floor to 1/num ns
        bt=b*F(d,n)
        s.set(n,d,b)
        s.debt=max(F(0),bt-nt) if tok>=0 else bt+nt
        s.t=e;s.ev=max(s.ev,e) if same else e+max(0,ceil(s.debt-bt))
    def idle(s,now):
        if s.unl: return True
        if s.zero: return s.debt==0
        return s.debt==0 or (now>=s.t and now-s.t>=s.debt)
class Key:
    def __init__(s,n,d,b,mx): s.a=(n,d,b);s.m={};s.mx=mx;s.f=Lim(n,d,b)
    def get(s,k,now,w):
        if w==0 or s.f.unl or k in s.m: return s.m.get(k,None) or Lim(*s.a),True
        if w>s.a[2]: return Lim(*s.a),True
        if s.mx and len(s.m)>=s.mx:
            s.retain(now)
            if len(s.m)>=s.mx: return None,False
        return Lim(*s.a),True
    def retain(s,now):
        x=[k for k,l in s.m.items() if l.idle(now)]
        for k in x: del s.m[k]
        return len(x)
L=[];E=[]
def a(l,e): L.append(l);E.append(e)
def red(n,d):
    if d==0: return 0,0
    if n==0: return 0,1
    g=gcd(n,d);return n//g,d//g
def wild(e): return lambda o:True if len(o)==len(e) and all(x==y or y=='?' for x,y in zip(o,e)) else e
def rr():
    r=R.random()
    if r<.05: return 0,0
    if r<.1: return 0,5
    if r<.4: return 1,R.choice([1,2,10,100,1000,10**9])
    if r<.7: return R.randrange(1,20),R.choice([1,7,10,100,1001])
    if r<.85: return R.choice([3,1000,1500,999983,10**9+7,7*10**9]),10**9
    return R.choice([1,3,1023,1025,2**32+1,M,R.randrange(1,2**64)]),R.choice([1,2**32,M,M-1,R.randrange(1,2**64)])
while len(L)<N:
    n,d=rr();b=R.choice([0,1,1,2,3,5,10,100,1000]) if R.random()<.93 else R.choice([M,2**63,2**32])
    mx=R.choice([0,0,0,3]);n,d=red(n,d)
    a(f'n {n} {d} {b} {mx}','')
    l=Lim(n,d,b);ks=Key(n,d,b,mx)
    per=float(F(d,n)) if n else 10
    step=max(1,min(2**60,int(per*R.choice([.1,.5,1,3]))))
    now=R.choice([0,0,1000,10**18,M-3*step]) ;now=max(0,min(M,now))
    A={'ok':(n<=1024 and b*d<=M),'org':None,'l':Lim(n,d,b),'m':0}
    back=R.random()<.3
    rl=[];rk=[];cancelled=False;resmode=R.random()<.6;setmode=R.random()<.4;Ldirty=False
    zc=[False]
    def mask(p):
        if back: p[1]=p[2]=None
        if zc[0]: p[2]=None
        return p
    keys=1 if R.random()<.6 else 6
    kdirty=False
    huge=now>2**63 or step>2**55
    for _ in range(R.randrange(10,150)):
        now=min(M,now+R.choice([0,0,1,R.randrange(step+1),step,2*step]))
        t=max(0,now-R.randrange(2*step+1)) if back and R.random()<.15 else now
        k=R.randrange(keys);w=R.choice([1,1,1,0,2,b,b+1 if b<M else 1,R.randrange(b+1)]) if R.random()<.5 else 1
        r=R.random()
        # atomic comparable only while times monotone from latched origin & not reconfig'd & away from horizon
        aok=A['ok'] and not back and not huge and (now+10)*max(n,1)<2**62 and b*max(d,1)<2**62
        def two(x,y,lx,ax):
            p=mask([x]*3)+([lx,ax] if k==0 else [])
            def ck(o,p=p):
                q=o.split(' ')[:-1]
                if len(q)!=len(p): return p
                for i,(g,h) in enumerate(zip(q,p)):
                    if h is not None and g!=h: return p
                return True
            return ck
        if r<.45 or (r<.7 and not resmode):
            if r<.1:
                x,ok=ks.get(k,t,1)
                kr=False
                if ok:
                    kr=x.check(t,1)=='A'
                    if kr and not ks.f.unl: ks.m[k]=x
                e=''.join('?' if q is None else q for q in mask([str(int(kr))]*3))
                if k==0:
                    lr=l.check(t,1)=='A';ar=A['l'].check(t,1)=='A'
                    e2=e+str(int(lr))+(str(int(ar)) if aok else '?')
                    a(f'a {k} {t}',wild(e2))
                else: a(f'a {k} {t}',wild(e))
                continue
            x,ok=ks.get(k,t,w)
            if ok:
                kr=x.check(t,w)
                if kr=='A' and w and not ks.f.unl: ks.m[k]=x
            else: kr='E'
            lr=ar=None
            if k==0: lr=l.check(t,w);ar=A['l'].check(t,w)
            a(f'c {k} {t} {w}',two(kr,0,lr,ar if aok else None));st[kr[0]]+=1
        elif r<.7:
            mw=R.choice([0,1,step,3*step,M,R.randrange(5*step+1)])
            x,ok=ks.get(k,t,w)
            if ok:
                kr,q=x.reserve(t,w,mw)
                if q:
                    rk.append((k,q))
                    if w and not ks.f.unl: ks.m[k]=x
            else: kr='E'
            lr=ar=None
            if k==0:
                lr,q=l.reserve(t,w,mw)
                if q: rl.append(q)
                ar,_=A['l'].reserve(t,w,mw)
            a(f'r {k} {t} {w} {mw}',two(kr,0,lr,ar if aok else None));st['r'+kr[0]]+=1
        elif r<.78 and resmode and rk:
            i=R.randrange(len(rk)) if R.random()<.5 else len(rk)-1
            if rk[i] is None: continue
            kk,q=rk[i];j=len(rl)-1 if rl else 99999
            if kk in ks.m: ks.m[kk].cancel(t,q,False)
            if kk==0 and rl: l.cancel(t,rl[j])
            zc[0]=True;a(f'x {kk} {t} {i} {j}','');st['x']+=1
        elif r<.88:
            x=ks.m.get(k) or ks.f
            v=str(x.avail(t));lv=str(l.avail(t)) if k==0 else None
            pp=mask([v]*3)+([lv] if k==0 else [])
            a(f'v {k} {t}',lambda o,p=pp:True if all(h is None or g==h for g,h in zip(o.split(' '),p)) else p)
        elif r<.93 and setmode and not huge:
            n2,d2=rr() if R.random()<.5 else (l.n,l.d);b2=R.choice([0,1,2,5,50])
            if R.random()<.5: b2=l.b
            if n2>10**10 or d2>10**10: continue
            l.conf(t,n2,d2,b2);a(f's 0 {t} {n2} {d2} {b2}','');st['s']+=1
        elif r<.96:
            c=ks.retain(t);pp=mask([str(c)]*3)+mask([str(len(ks.m))]*3)
            a(f'e 0 {t}',lambda o,p=pp:True if all(h is None or g==h for g,h in zip(o.split(' '),p)) else p)
        else:
            rk=[None if z and z[0]==k else z for z in rk];p=ks.m.pop(k,None);a(f'd {k} {t}',wild(''.join('?' if q is None else q for q in mask([str(int(p is not None))]*3))))
print('seed',seed,'ops',len(L),'bad',cmp('pr_rate',L,E,ctx=25),dict(st))
