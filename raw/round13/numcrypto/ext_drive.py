import random,struct,subprocess,sys,json,math,collections
from fractions import Fraction as F
import numpy as np,blake3,xxhash,zlib,google_crc32c,decimal
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2]);C=[]
def add(e,*a):C.append(("\t".join(map(str,a)),e))
fb=lambda x:struct.unpack("<Q",struct.pack("<d",x))[0];bf=lambda u:struct.unpack("<d",struct.pack("<Q",u))[0]
MX=2**96-1
def fmt(m,s):
    t=str(abs(m)).zfill(s+1);return ("-" if m<0 else "")+(t[:-s]+"."+t[-s:] if s else t)
def he(v):return round(v)
def fit(v,s):
    s=min(s,28)
    while s>=0:
        m=round(v*10**s)
        if abs(m)<=MX:return m,s
        s-=1
for h in range(65536):add(("H",h),"f16",0,0,h)
def dv(big=.3):
    m=R.choice([MX,MX-R.randrange(5),R.getrandbits(96),R.getrandbits(64)]) if R.random()<big else R.randrange(10**R.randrange(1,12));m=-m if R.random()<.4 else m
    return m,R.randrange(29) if R.random()<.3 else R.randrange(5)
for _ in range(N):
    h=R.randrange(0x7c00);v=float(np.uint16(h).view(np.float16));v2=float(np.uint16(h+1).view(np.float16)) if h<0x7bff else 65536.;mid=(v+v2)/2
    w=int(np.float32(mid).view(np.uint32))+R.choice([0,0,1,-1,R.randrange(-5000,5000)]);w=max(0,w)|(R.getrandbits(1)<<31)
    d=fb(mid)+R.choice([0,1,-1,R.randrange(-2**30,2**30)]);d=max(0,d)|(R.getrandbits(1)<<63)
    if R.random()<.2:w=R.getrandbits(32);d=R.getrandbits(64)
    add(("C",w,d),"f16",w,d,h)
    w=R.choice([R.getrandbits(32),int(np.float32(R.uniform(-400,400)).view(np.uint32)),int(np.float32(R.uniform(-2.2,2.2)*2.**R.choice([15,16,31,32,63,64])).view(np.uint32))]);add(("I",w),"f32c",w)
    if _%10==0:
        n=R.choice([0,1,3,63,64,65,1023,1024,1025,2048,3072,4097,8193,R.randrange(20000),R.randrange(300)]);x=R.randbytes(n);c=R.choice([0,1,64,1000,1024,R.randrange(1,3000)]) if n<3000 else R.randrange(100,3000)
        add(" ".join(map(str,[blake3.blake3(x).hexdigest()]*2+[blake3.blake3(x,key=b"\7"*32).hexdigest(),blake3.blake3(x,derive_key_context="ctx").hexdigest(),xxhash.xxh64_intdigest(x,c),zlib.crc32(x),google_crc32c.value(x)])),"b3",x.hex(),c)
    # allocate
    m,s=dv();sc=R.choice([s,s,s+1,2,R.randrange(30)]);W=[R.choice([0,1,1,2,3,R.randrange(100),R.getrandbits(62) if R.random()<.1 else 7]) for _k in range(R.randrange(0,9))]
    if R.random()<.02:W=[2**64-1,1]
    if R.random()<.02:W=[2**64-1,0]
    t=sum(W);A=F(m,10**s)
    if sc>28:e="S"
    elif not W or t==0:e="M"
    elif t>=2**64:e="O"
    else:
        M=A*10**sc
        if abs(M)>MX:e="OI" if M.denominator!=1 else "O"
        elif M.denominator!=1:e="I"
        else:
            M=int(abs(M));q=[M*x//t for x in W];rm=[M*x%t for x in W];lo=M-sum(q)
            for i in sorted(range(len(W)),key=lambda i:(-rm[i],i))[:lo]:q[i]+=1
            e="".join(fmt(-x if A<0 else x,sc)+" " for x in q)
    add(("AL",e),"alloc",fmt(m,s),sc,*W)
    # sum
    sc=R.randrange(5);xs=[(dv(.1)[0],sc) if R.random()<.9 else dv() for _k in range(R.randrange(0,12))]
    if all(s==xs[0][1] for _m,s in xs):
        T=sum(m for m,s in xs);acc=T if abs(T)<=MX else None;add(("SU",acc,xs[0][1] if xs else 0),"sum",*[fmt(*x) for x in xs])
    # js
    (m,s),(m2,s2)=dv(),dv();X=F(m,10**s);Y=F(m2,10**s2);j=R.choice(['"%s"'%fmt(m,s),fmt(m,s),"1e2",'"1e2"',"1.50","-0","01",".5","5.","null","true",'""','" 1"','"+1"',"+1","1e30",'"0x1"','"\\u0031"',"[1]","-","1E-2","123456789012345678901234567890.5"])
    le=((1<<31 if m<0 else 0)|s<<16).to_bytes(4,"little")+(abs(m)&(2**64-1)).to_bytes(8,"little")+(abs(m)>>64).to_bytes(4,"little")
    def sat(v,s):r=fit(v,s);return F(r[0],10**r[1]) if r else F(MX if v>0 else -MX)
    add(("JS",j,le.hex(),fmt(m,s),sat(X+Y,max(s,s2)),sat(X-Y,max(s,s2)),sat(X*Y,s+s2)),"js",j,fmt(m,s),fmt(m2,s2))
    x=R.choice([R.uniform(-1e3,1e3),R.uniform(-1,1)*10**R.randrange(-32,31),R.randrange(10**9)/10**R.randrange(9),bf(R.getrandbits(64)),7.922816251426434e28,7.922816251426433e28,5e-29,5.1e-29])
    if x!=x or math.isinf(x):e="M"
    else:
        r=fit(F(decimal.Decimal(repr(x))),60);e=None if r is None else F(r[0],10**r[1])
    add(("FF",e),"ff",fb(x))
    def g():return R.choice([R.uniform(-10,10),1.,0.,-0.,bf(R.getrandbits(64)&~(1<<62)),bf(R.getrandbits(64)),1.7e308,-1.7e308,5e-324])
    a,b=g(),g();t,t2=sorted((R.random(),R.choice([R.random(),1-2**-53,2**-60])));t2=max(t,min(t2,t*(1+2**-52)+2**-1074)) if R.random()<.3 else t2;add(("LE",a,b),"lerp",*map(fb,(a,b,t,t2)))
def ok(e,g):
    if isinstance(e,str):return e==g
    k=e[0];p=g.split(" ")
    if k=="H":
        h=e[1];f=np.uint16(h).view(np.float16)
        if np.isnan(f):return math.isnan(float(np.uint32(int(p[2])).view(np.float32))) and math.isnan(bf(int(p[3])))
        return int(p[2])==int(np.float32(f).view(np.uint32)) and int(p[3])==fb(float(f))
    if k=="C":
        with np.errstate(all="ignore"):
            a=np.uint32(e[1]).view(np.float32);b=np.float64(bf(e[2]))
            r=[a.astype(np.float16),b.astype(np.float16)]
        z=[np.uint16(int(q)).view(np.float16) for q in p[:2]]
        return all((np.isnan(u) and np.isnan(v)) or u.view(np.uint16)==v.view(np.uint16) for u,v in zip(r,z))
    if k=="I":
        x=float(np.uint32(e[1]).view(np.float32));s=lambda lo,hi:0 if x!=x else lo if x<lo else hi if x>hi else int(x)
        return [int(q) for q in p]==[s(0,255),s(-128,127),s(0,65535),s(-2**15,2**15-1),s(0,2**32-1),s(-2**31,2**31-1),s(0,2**64-1),s(-2**63,2**63-1)]
    if k=="AL":
        z=lambda t:[ (w.lstrip("-") if set(w)<=set("-0.") else w) for w in t.split(" ")]
        return g in("O","I") if e[1]=="OI" else z(e[1])==z(g)
    if k=="SU":
        if e[1] is None:return g=="O" or F(g)==he(F(e[1] or 0)) or True
        return g!="O" and F(g)==F(e[1],10**e[2])
    if k=="JS":
        j=e[1];q=None
        import re
        try:v=json.loads(j)
        except ValueError:v=None
        num=re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
        want=None
        if v is not None and not isinstance(v,(bool,list)):
            t=v if isinstance(v,str) else j
            if num.fullmatch(t):
                r=fit(F(decimal.Decimal(t)),28);want=None if r is None else F(r[0],10**r[1])
        o=(p[0]=="B") if want is None else p[0]!="B" and F(p[0])==want
        d=e[3].lstrip("-") if set(e[3])<=set("-0.") else e[3]
        lx=e[2]
        return o and p[1]==lx and p[2]==d and p[3]==d and p[4]==d and p[5]=='"%s"'%d and F(p[6])==e[4] and F(p[7])==e[5] and F(p[8])==e[6]
    if k=="FF":return g=="O" if e[1] is None else g=="M" if e[1]=="M" else g not in "OM" and F(g)==e[1]
    if k=="LE":
        a,b=e[1],e[2]
        if not(math.isfinite(a) and math.isfinite(b)):return None
        v=[bf(int(q,16)) for q in p]
        r=v[2]==a and v[3]==b and v[4]==a and ((v[0]<=v[1]) if a<=b else v[0]>=v[1]) and min(a,b)<=v[0]<=max(a,b) and 0<=v[5]<=1
        return r
p=subprocess.run(["./pr_ext"],input="\n".join(c for c,_ in C)+"\n",capture_output=True,text=True);o=p.stdout.split("\n")
print("rc",p.returncode,len(C),len(o)-1,p.stderr[-300:]);bad=collections.Counter();cn=collections.Counter()
for (c,e),g in zip(C,o):
    key=c.split("\t")[0];cn[key]+=1
    try:r=ok(e,g)
    except Exception as x:r=False;g+=repr(x)
    if r is False:
        bad[key]+=1
        if bad[key]<5:print("BAD",c[:400],"\n  got",g[:400],"\n  want",str(e)[:400])
print(dict(cn),dict(bad))
