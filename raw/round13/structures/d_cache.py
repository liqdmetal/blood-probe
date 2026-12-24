import random,sys,collections
from cm import *
M=2**64-1
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
def pk(t): return '-' if t is None else '%d:%d'%t
def oo(x): return '-' if x is None else str(x)
class S:
    F=['entries','weight','hits','misses','inserts','updates','evc','eve','rejo','reja','removed']
    def __init__(s):
        for f in s.F: setattr(s,f,0)
    def f(s): return ' '+','.join(str(getattr(s,f)) for f in s.F)
class Lru:
    def __init__(s,c): s.c=c;s.d=collections.OrderedDict();s.s=S()
    def st(s): s.s.entries=s.s.weight=len(s.d);return s.s.f()
    def push(s,k,v):
        if k in s.d:
            o=s.d[k];s.d[k]=v;s.d.move_to_end(k);s.s.updates+=1;return (k,o)
        ev=None
        if len(s.d)>=s.c: ev=s.d.popitem(last=False);s.s.evc+=1
        s.d[k]=v;s.s.inserts+=1;return ev
    def put(s,k,v):
        o=s.d.get(k);s.push(k,v);return o
class C:
    def __init__(s,me,mw,ttl,tti): s.me,s.mw,s.ttl,s.tti=me,mw,ttl,tti;s.d=collections.OrderedDict();s.s=S()
    # entry: v,w,deadline(None/inf),acc
    def W(s): return sum(e[1] for e in s.d.values()) if s.mw else len(s.d)
    def st(s): s.s.entries=len(s.d);s.s.weight=s.W();return s.s.f()
    def exp(s,e,now): return (e[2] is not None and now>=e[2]) or (s.tti>0 and max(0,now-e[3])>=s.tti)
    def purge(s,now):
        x=[k for k,e in s.d.items() if s.exp(e,now)]
        for k in x: del s.d[k]
        s.s.eve+=len(x);return len(x)
    def over(s): return (s.me and len(s.d)>s.me) or (s.mw and s.W()>s.mw)
    def fit(s,now):
        if s.over():
            s.purge(now)
            while s.over(): s.d.popitem(last=False);s.s.evc+=1
    def dl(s,now,ttl):
        t=s.ttl if ttl is None else ttl
        if ttl is None and s.ttl==0: return None
        return now+t if now+t<=M else None
    def put(s,k,v,w,now,ttl=None):
        if not s.mw: w=1
        e=s.d.get(k)
        big=s.mw and w>s.mw
        if big: s.s.rejo+=1
        if big or ttl==0:
            if e is None: return None
            del s.d[k]
            if s.exp(e,now): s.s.eve+=1;return None
            return e[0]
        if e is not None and s.exp(e,now): del s.d[k];s.s.eve+=1;e=None
        if e is not None:
            s.d[k]=[v,w,s.dl(now,ttl),max(e[3],now)];s.d.move_to_end(k);s.s.updates+=1;s.fit(now);return e[0]
        s.d[k]=[v,w,s.dl(now,ttl),now];s.s.inserts+=1;s.fit(now);return None
    def get(s,k,now):
        e=s.d.get(k)
        if e is None: s.s.misses+=1;return None
        if s.exp(e,now): del s.d[k];s.s.eve+=1;s.s.misses+=1;return None
        e[3]=max(e[3],now);s.d.move_to_end(k);s.s.hits+=1;return e[0]
    def nxt(s):
        x=[e[2] for e in s.d.values() if e[2] is not None]
        if s.tti: x+=[e[3]+s.tti for e in s.d.values() if e[3]+s.tti<=M]
        return min(x) if x else None
L=[];E=[]
def a(l,e): L.append(l);E.append(e)
while len(L)<N:
    if R.random()<.4:
        c=R.choice([1,2,3,5,8,17,100]);l=Lru(c);a(f'ln {c}','');K=R.choice([c+1,c*2+1,3*c+4,2**20])
        kk=lambda: R.randrange(K)*(R.choice([1,1,2**32,2**56]) if seed%2 else 1)%2**64
        for _ in range(R.randrange(20,800)):
            r=R.random();k=kk();v=R.randrange(1000)
            if r<.3: a(f'lp {k} {v}',oo(l.put(k,v)))
            elif r<.45: a(f'lu {k} {v}',pk(l.push(k,v)))
            elif r<.65:
                x=l.d.get(k)
                if x is None: l.s.misses+=1
                else: l.s.hits+=1;l.d.move_to_end(k)
                a(f'lg {k}',oo(x))
            elif r<.7: a(f'lk {k}',oo(l.d.get(k)))
            elif r<.78:
                x=l.d.pop(k,None)
                if x is not None: l.s.removed+=1
                a(f'lr {k}',oo(x))
            elif r<.82:
                if k in l.d: l.d.move_to_end(k)
                a(f'lm {k}',str(int(k in l.d)))
            elif r<.86:
                x=l.d.popitem(last=False) if l.d else None
                if x: l.s.removed+=1
                a('lo 0',pk(x))
            elif r<.87: l.d.clear();a('lc 0','')
            elif r<.89:
                l.c=R.randrange(1,2*c+2);n=0
                while len(l.d)>l.c: l.d.popitem(last=False);n+=1;l.s.evc+=1
                a(f'lz {l.c}',str(n))
            else:
                ks=list(l.d)[::-1]
                g=lambda i: (ks[i],l.d[ks[i]]) if ks else None
                a('la 0',''.join(f'{k},' for k in ks)+' '+pk(g(-1))+pk(g(0))+l.st())
    else:
        big=R.random()<.15
        me=R.choice([0,1,3,10,60]);mw=R.choice([0,0,5,50,M,M-3,2**63]) if big or R.random()<.6 else 0
        if not me and not mw: me=7
        ttl=R.choice([0,0,10,100,M-5]);tti=R.choice([0,0,10,60,M-5])
        lfu=R.random()<.3
        c=C(me,mw,ttl,tti);a(f'cn {me} {mw} {ttl} {tti} {int(lfu)}','')
        now=R.choice([0,1000,M-300]);K=R.choice([3,12,100])
        for _ in range(R.randrange(20,600)):
            now=min(M,now+R.choice([0,0,1,2,5,30]))
            if R.random()<.05: t=max(0,now-R.randrange(100))
            else: t=now
            r=R.random();k=R.randrange(K);v=R.randrange(1000)
            w=R.choice([0,1,2,R.randrange(1,8),R.randrange(mw//2+2),mw,mw+1 if mw<M else 1]) if mw else 1
            tl=R.choice([0,1,5,20,200,M,M-t])
            X=lambda e: None if lfu else e
            if r<.35: a(f'cp {k} {v} {w} {t}',X(oo(c.put(k,v,w,t))))
            elif r<.45: a(f'ct {k} {v} {w} {t} {tl}',X(oo(c.put(k,v,w,t,tl))))
            elif r<.7: a(f'cg {k} {t}',X(oo(c.get(k,t))))
            elif r<.78:
                e=c.d.get(k);x=e[0] if e and not c.exp(e,t) else None
                a(f'ck {k} {t}',X(oo(x)+str(int(x is not None))))
            elif r<.84:
                e=c.d.pop(k,None);x=None
                if e:
                    if c.exp(e,t): c.s.eve+=1
                    else: x=e[0];c.s.removed+=1
                a(f'cr {k} {t}',X(oo(x)))
            elif r<.9: a(f'cx {t}',X(f'{c.purge(t)} {oo(c.nxt())}'))
            elif r<.92:
                x=c.d.popitem(last=False) if c.d else None
                if x: c.s.removed+=1;x=(x[0],x[1][0])
                a('co 0',X(pk(x)))
            elif r<.94 and not lfu:
                nm=R.choice([0,2,9,30]);nw=R.choice([0,0,4,60,M]) 
                if not nm and not nw: nm=4
                b=len(c.d)
                if nw and not c.mw:
                    for e in c.d.values(): e[1]=1
                c.me,c.mw=nm,nw
                if not c.over(): c.purge(t)
                c.fit(t);mw=nw
                a(f'cz {nm} {nw} {t}',str(b-len(c.d)))
            else:
                if lfu:
                    def ck(o,me=me,mw=mw):
                        n,w,st=o.split(' ');s=list(map(int,st.split(',')))
                        if s[0]!=int(n) or (me and int(n)>me) or (mw and int(w)>mw): return 'cap'
                        return True
                    a('cs 0',ck)
                else: a('cs 0',f'{len(c.d)} {c.W()}{c.st()}')
print('seed',seed,'ops',len(L),'bad',cmp('pr_cache',L,E))
