import random,sys,struct,math,collections
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);mode=sys.argv[3] if len(sys.argv)>3 else 'BCHMK'
R=random.Random(seed);L=[];E=[];st=collections.Counter();agg=collections.defaultdict(list)
f=lambda s:struct.unpack('<d',struct.pack('<Q',int(s)))[0]
b=lambda x:repr(float(x))
def add(l,e): L.append(l);E.append(e)
wires=collections.defaultdict(list)
def bloom():
    n=R.choice([1,2,10,100,1000,5000]);p=R.choice([.5,.1,.03,.01,.001,.0001]);pr=R.choice([1000,4000]);k=R.choice('uub')if R.random()<.8 else's'
    def ck(o):
        t=o.split(' ')
        if len(t)<4 or t[0]!='0' or t[3]!='111': return False
        agg['B',p].append((int(t[1]),pr,n));est=f(t[2])
        if len(t)>4 and t[4]: wires['B'].append(t[4])
        return n<100 or abs(est-n)<=n*.25 or p==.5
    add(f'B {n} {p} {R.getrandbits(64)} {pr} {k}',ck)
def cuckoo():
    cap=R.choice([1,2,4,7,30,200,1000,5000]);bits=R.choice([8,12,16]);n=int(cap*R.choice([.3,.8,1,1,1.2,3]))+R.randrange(3);pr=3000
    def ck(o):
        t=o.split(' ')
        if len(t)<9: return False
        fn,fp,full,ln,cp=map(int,t[:5])
        agg['C',bits].append((fp,pr,n));st['full']+=full
        if fn or t[5]!='1' or ln!=n-full or cp<ln: return False
        if n<=cap and full: agg['cfull',cap].append(full)
        rem=int(t[6]);f2=int(t[7]);l2=int(t[8])
        if len(t)>9 and t[9]: wires['C'].append(t[9])
        return rem==0 and f2==0 and l2<=ln
    add(f'C {cap} {n} {bits} {R.getrandbits(64)} {pr} {R.choice("us")}',ck)
def hll():
    p=R.choice([4,5,8,10,12,14]);n=R.choice([0,1,5,50,500,5000,20000]);
    def ck(o):
        t=o.split(' ');e=[f(x) for x in t[:4]]
        if t[4]!='11' or t[1]!=t[3]: return False
        if t[2]!=t[3] : st['merged!=ertl']+=1
        if len(t)>5 and t[5]: wires['H'].append(t[5])
        if n==0: return e==[0.]*4
        agg['H',p].append((e[0]/n-1,e[1]/n-1,n))
        s=1.3/math.sqrt(2**p);return abs(e[0]/n-1)<6*s+1.5/n and abs(e[1]/n-1)<6*s+1.5/n
    add(f'H {p} {n} {R.getrandbits(64)} {R.choice("usb")}',ck)
def cm_():
    w=R.choice([1,2,7,32,100,1000]);d=R.choice([1,2,3,5,8]);m=R.choice([1,5,50,300]);big=R.random()<.1
    items=[(R.randrange(R.choice([5,60,10**6])),R.randrange(2**63) if big and R.random()<.2 else R.randrange(20)) for _ in range(m)]
    T=collections.Counter()
    for k,c in items: T[k]+=c
    tot=sum(c for _,c in items);S=2**64-1
    h=collections.Counter()
    for i,(k,c) in enumerate(items):
        if i%2==0:h[k]+=c
    ip=min(S,sum(T[k]*h[k] for k in T))
    def ck(o):
        t=o.split(' ')
        if int(t[0])!=min(tot,S) or t[2]!='11' or int(t[1])<ip: return False
        if w>1 and t[4:] and t[4]: wires['M'].append(t[4])
        for (k,_),x in zip(items,t[3].split(',')):
            a,c=map(int,x.split(':'))
            if a<min(T[k],S) or c<min(T[k],S) or c>a or a>min(tot,S): return False
            agg['M',w,d].append((a-T[k],tot))
        return True
    add(f'M {w} {d} {R.getrandbits(64)} '+','.join(f'{k}:{c}' for k,c in items),ck)
def kll():
    k=R.choice([8,20,50,200,500]);k2=k if R.random()<.5 else R.choice([8,20,50,200,500]);n=R.choice([1,2,7,8,30,200,1000,4000]);sp_=R.choice([n,n,n//2,1,n-1,0])
    if sp_==0: sp_=n
    d=R.randrange(5)
    v=[R.random() if d==0 else R.randrange(10) if d==1 else i if d==2 else -i if d==3 else R.gauss(0,1)*10**R.randrange(-200,200) for i in range(n)]
    v=[float(x) for x in v];s=sorted(v);import bisect
    pr=[R.choice(v) for _ in range(10)]+[s[0],s[-1],s[0]-1,s[-1]+1,-1e308,1e308,0.0,-0.0]
    qs=[0.,1.,.5]+[R.random() for _ in range(6)]
    ks=min(k,k2) if sp_<n else k
    def ck(o):
        t=o.split(' ')
        if int(t[0])!=n or f(t[1])!=s[0] or f(t[2])!=s[-1] or t[4]!='1' or not t[6].endswith(',1'): return 'basic'
        if len(t)>7 and t[7]: wires['K'].append(t[7])
        me=0
        for x,q in zip(pr,t[5].split(',')):
            a,c=map(f,q.split(':'));ra=bisect.bisect_right(s,x)/n;rc=bisect.bisect_left(s,x)/n
            me=max(me,abs(a-ra),abs(c-rc))
        if n==ks and sp_<n and me>1e-12: st['kll-merge-n==k']+=1;return True
        if n<=ks and me>1e-12: return f'exact {me} n={n} k={ks}'
        if n>ks: agg['K',ks].append(me)
        if me>3.5/ks+1e-9 and ks>8 or me>.9: return f'err {me} k={ks}'
        Q=[f(x) for x in t[6].split(',')[:-1]]
        if Q[0]!=s[0] or Q[1]!=s[-1] or any(x not in S_ for x in Q): return 'q'
        if n<=ks:
            for q,x in zip(qs,Q):
                lo=bisect.bisect_left(s,x)/n;hi=bisect.bisect_right(s,x)/n
                if not(lo-1/n-1e-9<=q<=hi+1/n+1e-9): return f'quant {q} {x} {lo} {hi}'
        return True
    S_=set(v)
    add(f'K {k} {k2} {R.getrandbits(64)} {sp_} {",".join(map(b,v))} {",".join(map(b,pr))} {",".join(map(b,qs))}',ck)
F=dict(B=bloom,C=cuckoo,H=hll,M=cm_,K=kll)
for _ in range(N): F[R.choice(mode)]()
bad=cmp('pr_sketch',L,E,0,4)
for k in sorted(agg,key=str):
    v=agg[k]
    if k[0] in 'BC': 
        fp=sum(x[0] for x in v);T=sum(x[1] for x in v);print(k,'fpr',fp/T,'cases',len(v))
    elif k[0]=='H':
        w=[x for x in v if x[2]>=500]
        if w: print(k,'rse*sqrt(m) hip',round(math.sqrt(sum(x[0]**2 for x in w)/len(w)*2**k[1]),3),'ertl',round(math.sqrt(sum(x[1]**2 for x in w)/len(w)*2**k[1]),3),len(w))
    elif k[0]=='K': v=sorted(v);print(k,'max rank err*k p50',v[len(v)//2]*k[1],'p99',v[int(len(v)*.99)]*k[1],len(v))
    elif k[0]=='M':
        e=math.e/k[1];print(k,'P(err>e/w*N)',sum(1 for a,t in v if a>e*t)/len(v),'delta',math.exp(-k[2]),len(v))
    else: print(k,len(v),v[:8])
# mutated wires: must not crash
W=[]
for k,ws in wires.items():
    for _ in range(min(3000,len(ws)*20)):
        x=bytearray.fromhex(R.choice(ws))
        for _ in range(R.randrange(4)):
            c=R.randrange(4)
            if not x: break
            i=R.randrange(min(len(x),40) if R.random()<.7 else len(x))
            if c==0:x[i]^=1<<R.randrange(8)
            elif c==1:x[i]=R.choice([0,255,127,128,1,R.randrange(256)])
            elif c==2:del x[R.randrange(len(x)):]
            else:x+=bytes(R.randrange(1,9))
        if x: W.append(f'W {k} {x.hex()}')
R.shuffle(W);o=run('pr_sketch',W);c=collections.Counter((w[2],('ERR' if x.endswith('ERR') else x[:3] if w[2]=='C' else x[:1])) for w,x in zip(W,o))
print('wire',len(W),dict(c));print('seed',seed,'n',N,'bad',bad,dict(st))
