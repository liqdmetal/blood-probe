import random,sys,struct,math,collections
from fractions import Fraction as Fr
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed);L=[];E=[];U=2**64-1;M=2**32
f=lambda s:struct.unpack('<d',struct.pack('<Q',int(s)))[0]
f32=lambda x:struct.unpack('<f',struct.pack('<f',x))[0]
def ru(): return R.choice([R.randrange(5),R.randrange(1000),R.getrandbits(32),R.getrandbits(R.randrange(1,65)),U-R.randrange(5),R.randrange(1,200)*10**9+R.randrange(-2,3)])
def tb():
    num,den=R.choice([(24000,1001),(30000,1001),(60,1),(25,1),(1,1),(120000,1001),(R.getrandbits(R.randrange(1,65)),R.getrandbits(R.randrange(1,65)))])
    x=ru();
    if not num or not den: L.append(f'T b {num} {den} {x}');E.append('');return
    a=x*den*10**9//num;g=lambda t:((t+1)*num-1)//(den*10**9);b=g(x);c=1 if x==0 else g(x-1)+1
    # definitional: last frame with floor boundary <= t
    assert b*den*10**9//num<=x<(b+1)*den*10**9//num
    L.append(f'T b {num} {den} {x}');E.append(f'{min(a,U)} {min(b,U)} {min(c,U)} {int(a<=U)}{int(b<=U)}{int(c<=U)}')
def ts():
    fps=R.choice([1,24,25,30,60,120,144,240,7]);n=R.choice([1,2,3,4,5,6,7,8,9,11,15,16]);d=R.choice([0,1,90,180,270,359,360]);c=ru() if R.random()<.3 else R.randrange(10**10)
    cs=[min(U,max(0,c+R.randrange(-10**8,10**8))) for _ in range(R.randrange(4))]
    if R.random()<.2: cs.append(c)
    first=max([x for x in cs if x<=c],default=0);last=min([x-1 for x in cs if x>c],default=U)
    step=10**9//fps;half=step*d//720;lo=max(first,c-half);hi=min(last,c+half)
    fr=c//10**6;base=min(U,fr*10**9//fps);op=step*d//360
    def ck(o):
        t=o.split(' ')
        if [int(x) for x in t[:4]]!=[first,last,lo,hi]: return False
        taps=[int(x) for x in t[4].split(',')[:-1]];sub=[int(x) for x in t[5].split(',')[:-1]]
        if len(taps)!=n or taps!=sorted(taps) or not all(max(0,lo-1)<=x<=hi+1 and first<=x<=last for x in taps): return [first,last,lo,hi,'taps']
        for k,x in enumerate(sub):
            e=base if n<=1 or d==0 else min(U,max(0,Fr(base)-Fr(op,2)+Fr(op*(2*k+1),2*n)))
            if abs(x-e)>1: return ['sub',k,x,float(e)]
        if any(abs(f(x)-1)>2e-6 for x in t[6:9]): return 'w'
        return True
    L.append(f'T s {fps} {n} {d} {",".join(map(str,cs))} {c}');E.append(ck)
HX,HY,HZ,HW=0x9e3779b1,0x85ebca77,0xc2b2ae3d,0x27d4eb2f
def mix(h):
    s=(h*747796405+2891336453)%M;m=(((s>>((s>>28)+4))^s)*277803737)%M;return (m>>22)^m
def nh():
    s=R.getrandbits(32);c=[R.choice([R.randrange(-5,6),R.randrange(-2**31,2**31),2**31-1,-2**31]) for _ in range(4)]
    h=mix(s^((c[0]*HX+c[1]*HY+c[2]*HZ+c[3]*HW)%M));L.append(f'N h {s} '+' '.join(map(str,c)));E.append(str(h))
rep=[]
def co(): return R.choice([R.uniform(-50,50),R.uniform(-3,3),float(R.randrange(-9,9)),R.randrange(-9,9)+.5,R.uniform(-1e4,1e4),1e30,-1e30,2.**28,-2.**28,-0.0,1e-40])
def ng():
    k=R.choice(['v','p','s'])+R.choice('234');d=int(k[1]);s=R.getrandbits(32);c=[f32(R.uniform(-60,60)) for _ in range(4)];h=1/64
    if R.random()<.3:
        c=[f32(co()) for _ in range(4)]
        L.append(f'N {k} {s} '+' '.join(map(repr,c)));E.append(lambda o:all(math.isfinite(f(x)) for x in o.split()) and abs(f(o.split()[0]))<=1);return
    c=[round(x*4096)/4096 for x in c]
    i0=len(L)
    def q(c): L.append(f'N {k} {s} '+' '.join(map(repr,c)));E.append(lambda o:abs(f(o.split()[0]))<=1)
    q(c);q(c)
    for a in range(d):
        for t in(h,-h):
            z=list(c);z[a]+=t;q(z)
    rep.append((i0,d,h,k))
wor=[]
def np():
    px,py=R.choice([1,2,3,4,5,7,16,100]),R.choice([1,2,3,5,8,13]);s=R.getrandbits(32)
    x,y=[R.randrange(-40*256,40*256)/256 for _ in range(2)];i0=len(L)
    for a,b in((0,0),(R.randrange(-6,7),R.randrange(-6,7))):
        L.append(f'N per {s} {x+a*px!r} {y+b*py!r} 0 0 {px} {py}');E.append(lambda o:all(abs(f(v))<=1 for v in o.split()[:3]))
    wor.append((i0,x,y,px,py,s))
F=[tb,tb,ts,nh,ng,np]
for _ in range(N): R.choice(F)()
bad=cmp('pr_sketch',L,E,0,4);o=run('pr_sketch',L);o2=run('pr_sketch',L[::-1])[::-1]
print('nondeterministic',sum(a!=b for a,b in zip(o,o2)))
mx=collections.Counter();b2=0
for i,d,h,k in rep:
    a=[[f(x) for x in o[i+j].split()] for j in range(2+2*d)]
    for t in range(d):
        num=(a[2+2*t][0]-a[3+2*t][0])/(2*h);e=abs(num-a[0][1+t]);mx[k]=max(mx[k],e)
    if any(x!=0 for x in a[0][1+d:]): b2+=1
print('max |fd-grad|',dict(mx),'extra grad nonzero',b2)
def brute(x,y,px,py,s):
    ci,cj=math.floor(x),math.floor(y);r=[]
    for j in range(-3,4):
        for i in range(-3,4):
            w=(((ci+i)%px)*HX+((cj+j)%py)*HY)%M;h=mix(s^w);r.append((ci+i,cj+j,h,mix((s^0x517cc1b7)^w)))
    return r
JIT=[lambda h:((h&0xffff)+.5)/65536]
wb=pb=0
for i,x,y,px,py,s in wor:
    if o[i]!=o[i+1]: pb+=1; print('period',L[i],L[i+1],o[i],o[i+1]) if pb<4 else 0
    v=o[i].split();f1,f2=f(v[4]),f(v[5]);best=None
    for J in JIT:
        c=sorted((math.hypot(a+J(h)-x,b+J(h>>16)-y),a+J(h)-x,b+J(h>>16)-y,cid) for a,b,h,cid in brute(x,y,px,py,s))
        if abs(c[0][0]-f1)<1e-5 and abs(c[1][0]-f2)<1e-5 and (abs(c[0][0]-c[1][0])<1e-5 or (c[0][3]==int(v[8]) and abs(c[0][1]-f(v[6]))<1e-5 and abs(c[0][2]-f(v[7]))<1e-5)): best=1
    if not best: wb+=1; print('worley',L[i],f1,f2,c[:2],v[8]) if wb<4 else 0
print('seed',seed,'lines',len(L),'bad',bad,'period-bad',pb,'worley-bad',wb,'of',len(wor))
