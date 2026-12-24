import random,subprocess,sys,struct,math,collections,decimal
from fractions import Fraction as F
import numpy as np
sys.set_int_max_str_digits(0)
area=sys.argv[1];seed=int(sys.argv[2]);N=int(sys.argv[3]);R=random.Random(seed)
C=[]
def add(e,*a):C.append(("\t".join(map(str,a)),e))
def fb(x):return struct.unpack("<Q",struct.pack("<d",x))[0]
def bf(u):return struct.unpack("<d",struct.pack("<Q",u))[0]
def f32b(x):return struct.unpack("<I",struct.pack("<f",x))[0]
def tdiv(a,b):q=abs(a)//abs(b);return -q if (a<0)!=(b<0) else q
def bigv(mx=2000):
    n=R.choice([0,1,2,31,32,33,63,64,65,127,128,129,191,192,193,255,256,R.randrange(300),R.randrange(mx)]);k=R.randrange(6)
    if k==0:v=(1<<n)-1
    elif k==1:v=1<<n
    elif k==2:v=(1<<n)+R.choice([-1,1])
    elif k==3:
        v=0
        for _ in range(n//64+1):v=v<<64|R.choice([0,2**64-1,2**63,1,R.getrandbits(64),2**63-1,2**32])
    else:v=R.getrandbits(n) if n else 0
    v=abs(v);return -v if R.random()<.5 else v
D="0123456789abcdefghijklmnopqrstuvwxyz"
def rad(v,r):
    if v==0:return "0"
    s="";a=abs(v)
    while a:a,d=divmod(a,r);s=D[d]+s
    return ("-" if v<0 else "")+s
def tof(v):
    try:return float(v)
    except OverflowError:return math.inf if v>0 else -math.inf
def frac2f(v,neg0=False):
    if v==0:return 0.0
    try:r=v.numerator/v.denominator
    except OverflowError:return math.inf if v>0 else -math.inf
    return r
if area=="big":
    for i in range(N):
        mx=R.choice([300,2000,2000,20000]) if i%20==0 else 1500
        a,b=bigv(mx),bigv(mx)
        if R.random()<.2 and b:a=b*bigv(600)+R.choice([0,1,-1,b-1])
        for op,v in(("add",a+b),("sub",a-b),("mul",a*b),("and",a&b),("or",a|b),("xor",a^b)):add(v,"big",op,a,b)
        if b:q=tdiv(a,b);add(f"{q} {a-q*b} {q} {a-q*b}","big","dr",a,b)
        else:add("Z","big","dr",a,b)
        n=R.choice([0,1,63,64,65,128,R.randrange(3000)]);add(a<<n,"big","shl",a,n);add(a>>n,"big","shr",a,n)
        e=R.randrange(0,12);add(a**e,"big","pow",a,e)
        add("%016x"%fb(tof(a)),"big","tof64",a)
        m=(1<<R.randrange(53,1000))
        h=(R.getrandbits(53)|1<<52);sh=R.randrange(1,971);t=(h*2+1<<sh)+R.choice([-1,0,1]);add("%016x"%fb(tof(t)),"big","tof64",t);
        for t in ((2**54-1)<<970,((2**54-1)<<970)-1):add("%016x"%fb(math.inf if t==(2**54-1)<<970 else tof(t)),"big","tof64",t)
        l=a&(2**64-1);add(f"{l-2**64 if l>>63 else l} {l} {abs(a).bit_length()}","big","low",a)
        a2=R.choice([a,2**63,2**63-1,-2**63,-2**63-1,2**64,2**64-1,-1,0]);add(f"{a2 if -2**63<=a2<2**63 else 'O'} {a2 if 0<=a2<2**64 else 'O'}","big","chk",a2)
        r1,r2=R.randrange(2,37),R.randrange(2,37);s=rad(a,r1);
        if R.random()<.3:s=s.upper()
        if R.random()<.2:s=("-" if s[0]=="-" else R.choice(["","+"]))+"0"*R.randrange(40)+s.lstrip("-")
        add(rad(a,r2),"big","parse",s,r1,r2)
elif area.startswith("u") :
    W=int(area[1:]);M=2**W-1;H=W//2;tf=lambda b:"true" if b else "false"
    def uv(w=W):
        v=abs(bigv(w+1))&(2**w-1)
        return v
    for i in range(N):
        a,b=uv(),uv()
        if R.random()<.3 and b:a=min(M,b*uv()&M|0);
        if R.random()<.2 and b:a=(M//b)*b+R.choice([0,-1,b-1]);a=max(0,min(M,a))
        k="L" if a<b else "E" if a==b else "G"
        add(" ".join(map(str,[(a+b)&M,tf(a+b>M),(a*b)&M,tf(a*b>M),(a-b)&M,tf(a<b),(a+b+1)&M,tf(a+b+1>M),(a-b-1)&M,tf(a-b-1<0),k,min(M,a+b),max(0,a-b),min(M,a*b),abs(a-b),a*b>>W,a&b,a|b,a^b])),area,"ar",a,b)
        z=R.choice([1,2,2**64-1,2**63,2**32,R.getrandbits(64)|1,R.randrange(1,1000)])
        add("Z" if b==0 else f"{a//b} {a%b} {-(-a//b)} {a//z} {a%z} {(a*z+z)&M} {(a*z+z)>>W}",area,"dv",a,b,z)
        n=R.choice([0,1,63,64,65,W-1,W,W+1,R.randrange(W+5),2**64-1,2**63]);m=n%W
        bl=a.bit_length()
        add(" ".join(map(str,[(a<<n)&M if n<W else 0,a>>min(n,W),(a<<m)&M,a>>m,((a<<m)|(a>>(W-m)))&M,((a>>m)|(a<<(W-m)))&M,W-bl,(a&-a).bit_length()-1 if a else W,bin(a).count("1"),bl,int.from_bytes(a.to_bytes(W//8,"little"),"big"),int(bin(a)[2:].zfill(W)[::-1],2),math.isqrt(a),a^M,(-a)&M,tf(bin(a).count("1")==1)])),area,"sh",a,n)
        e=R.choice([0,1,2,3,R.randrange(300),2**63,2**64-1,R.getrandbits(64)]);base=R.choice([a,R.randrange(20),0,1])
        fit=None
        if base<=1 or e*(base.bit_length()-1)<=W: 
            p=base**e if base>1 else (1 if e==0 else base);fit=p if p<=M else None
        add(f"{pow(base,e,M+1)} {fit if fit is not None else 'O'}",area,"pow",base,e)
        sq=math.isqrt(a);
        for t in(sq*sq,max(0,sq*sq-1)):pass
        s=R.choice([str(a),hex(a),"0X"+hex(a)[2:].upper(),bin(a),oct(a),str(M),str(M+1),hex(M+1),str(M*10),"","-1","0x","1_0"," 1","000"+str(a),"0"*200+str(a),"0x"+"0"*200+"1"]);
        r=R.randrange(2,37)
        def ip(s):
            t=s[1:] if s[:1]=="+" else s
            base=10
            if t[:2].lower()=="0x":base=16;t=t[2:]
            elif t[:2].lower()=="0b":base=2;t=t[2:]
            elif t[:2].lower()=="0o":base=8;t=t[2:]
            return t,base
        def ev(t,base):
            if not t or any(c not in D[:base] for c in t.lower()):return "M"
            v=int(t,base);return str(v) if v<=M else "O"
        s2=s;t,bs=ip(s);
        add(("P",ev(t,bs),ev(s[1:] if s[:1]=="+" else s,r)),area,"parse",s,r)
        s=rad(R.choice([a,a,M,M+1]),r);t,bs=ip(s);add(("P",ev(t,bs),ev(s,r)),area,"parse",s,r)
        if W>128:
            u,v=uv(H),uv(H);x=R.choice([a,u*v+R.randrange(u) if u else a, u*(2**H-1)+R.choice([0,max(0,u-1),u])])&M
            d="Z" if u==0 else "O" if x//u>>H else f"{x//u} {x%u}"
            add(f"{u*v} {u*v+u} {d}",area,"wide",x,u,v)
elif area=="rat":
    fs=lambda f:str(f)
    def rv():
        k=R.randrange(5)
        if k==0:return F(R.randrange(-30,31),R.randrange(1,31))
        if k==1:return F(R.choice([2**63-1,-2**63,2**63,-2**63+1,1,R.getrandbits(63)]),R.choice([1,2**64-1,2**64,2**63,R.getrandbits(64)|1]))
        if k==2:return F(R.getrandbits(64)-2**63,R.getrandbits(64)|1)
        if k==3:return F(bigv(400),abs(bigv(400)) or 1)
        return F(bigv(1200),abs(bigv(1200)) or 1)
    tf=lambda b:"true" if b else "false"
    rh=lambda f:math.floor(f+F(1,2)) if f>=0 else -math.floor(-f+F(1,2))
    for i in range(N):
        a,b=rv(),rv()
        if R.random()<.1:b=a
        if R.random()<.1:b=a+F(1,2**R.randrange(1,300))
        k="L" if a<b else "E" if a==b else "G"
        s=f"{a+b} {a-b} {a*b} {k} {tf(a==b)} "
        if b==0:s+="Z"
        else:
            d=a/b;q=tdiv(d.numerator,d.denominator);r=a-q*b;qe=math.floor(d) if b>0 else math.ceil(d);s+=f"{d} {r} {q} {r} {qe} {a-qe*b}"
        add(s,"rat","ar",a,b)
        x=R.choice([a,F(R.randrange(-99,99),2),F(bigv(300),2**R.randrange(300)*5**R.randrange(30))])
        if R.random()<.3:# f64 midpoint stress
            m=R.getrandbits(53)|2**52;e=R.choice([R.randrange(-1130,960),R.randrange(-1130,-1070)]);x=F(2*m+1)*F(2)**e+R.choice([0,0,1,-1])*F(1,3)*F(2)**(e-R.randrange(1,200))
            if R.random()<.5:x=-x
        dd=x.denominator;tw=fv=0
        while dd%2==0:dd//=2;tw+=1
        while dd%5==0:dd//=5;fv+=1
        if dd==1:
            sc=max(tw,fv);v=str(abs(x.numerator)*10**sc//x.denominator).zfill(sc+1);ex=("-" if x<0 else "")+(v[:-sc]+"."+v[-sc:] if sc else v)
        else:ex="N"
        f=frac2f(x)
        if x<0 and f==0:f=-0.0
        exact=tf(not math.isinf(f) and F(f)==x)
        add(f"{math.trunc(x)} {math.floor(x)} {math.ceil(x)} {rh(x)} {round(x)} {x-math.trunc(x)} {ex} {fb(f):016x} {exact} {x.numerator}/{x.denominator} {(x>0)-(x<0)} {tf(x.denominator==1)}","rat","un",x)
        sc=R.choice([0,1,2,18,19,20,R.randrange(60)]);v=str(abs(rh(x*10**sc))).zfill(sc+1);
        add(("NZ",("-" if x<0 else "")+(v[:-sc]+"."+v[-sc:] if sc else v)),"rat","dec",x,sc)
        e=R.randrange(-9,10);y=R.choice([a,F(R.randrange(-5,6),R.randrange(1,6))]);add("Z" if y==0 and e<0 else y**e,"rat","pow",y,e)
        # parse
        t=R.choice(["","+","-"])+R.choice(["","0","007",str(R.getrandbits(R.randrange(1,90)))])+R.choice(["",".",".","."])+R.choice(["","0","50","00",str(R.getrandbits(R.randrange(1,90)))])+R.choice(["","","e5","E-7","e+30","e","e-","e0","E05","e-40"])
        if R.random()<.2:t=f"{R.choice(['','-','+'])}{R.getrandbits(80)}/{R.choice([0,1,'00',R.getrandbits(80),'-3','+3','',1.5])}"
        try:
            import re
            if re.fullmatch(r"[+-]?\d+/\d+",t):p=str(F(t)) 
            elif re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?",t):p=str(F(decimal.Decimal(t)))
            else:p="M"
        except ZeroDivisionError:p="Z"
        add(p,"rat","parse",t)
elif area=="dec":
    MX=2**96-1
    def rnd(v,m):
        fl=math.floor(v)
        if v==fl:return fl
        d=v-fl;up=fl+1
        if m==5:return up
        if m==6:return fl
        if m==3:return fl if v>0 else up
        if m==4:return up if v>0 else fl
        if d!=F(1,2):return fl if d<F(1,2) else up
        if m==0:return fl if fl%2==0 else up
        if m==1:return up if v>0 else fl
        return fl if v>0 else up
    def fmt(m,s):
        t=str(abs(m)).zfill(s+1);return ("-" if m<0 else "")+(t[:-s]+"."+t[-s:] if s else t)
    def fit(v,s,mode):
        s=min(s,28)
        while s>=0:
            m=rnd(v*10**s,mode)
            if abs(m)<=MX:return m,s
            s-=1
        return None
    def dv():
        k=R.randrange(7);sc=R.choice([0,0,1,2,28,27,R.randrange(29)])
        m=R.choice([0,1,5,10,MX,MX-1,2**64-1,2**64,2**32,10**28,5*10**R.randrange(28),R.getrandbits(R.randrange(1,97)),R.getrandbits(96),R.randrange(1000),R.randrange(10**6)*10**R.randrange(20)])
        return (-m if R.random()<.5 else m),sc
    V=lambda p:F(p[0],10**p[1])
    for i in range(N):
        a,b=dv(),dv();mode=R.randrange(7);sa,sb=fmt(*a),fmt(*b);A,B=V(a),V(b)
        if a[0]==0:sa=sa.lstrip("-")
        def num(r):return ("V",None if r is None else F(r[0],10**r[1]))
        add(num(fit(A+B,max(a[1],b[1]),mode)),"dec","add",sa,sb,mode);add(num(fit(A-B,max(a[1],b[1]),mode)),"dec","sub",sa,sb,mode)
        add(num(fit(A*B,a[1]+b[1],mode)),"dec","mul",sa,sb,mode)
        if B:
            r=fit(A/B,28,mode);add(num(r),"dec","div",sa,sb,mode)
            add(num(r) if r and V(r)==A/B else ("X",r),"dec","divx",sa,sb,mode)
            q=tdiv((A/B).numerator,(A/B).denominator);add(fmt(int((A-q*B)*10**max(a[1],b[1])),max(a[1],b[1])),"dec","rem",sa,sb)
        else:add("Z","dec","div",sa,sb,mode)
        k="L" if A<B else "E" if A==B else "G"
        b2=b
        add(f"{k} {'true' if A==B else 'false'} {'true' if A==B else 'H'}","dec","cmp",sa,sb)
        # equal values different scale
        m=R.getrandbits(R.randrange(1,60));s=R.randrange(15);z=R.randrange(12);add("E true true","dec","cmp",fmt(m,s),fmt(m*10**z,s+z))
        sc=R.choice([0,2,28,29,R.randrange(29)])
        for op,v in(("mulr",A*B),("divr",A/B if B else None)):
            if v is None:continue
            m=rnd(v*10**sc,mode);add("S" if sc>28 else "O" if abs(m)>MX else fmt(m,sc),"dec",op,sa,sb,mode,sc)
        dp=R.randrange(29)
        def at(d,mode):
            m=rnd(A*10**d,mode);return fmt(m,d) if abs(m)<=MX else "O"
        rd=sa if dp>=a[1] else at(dp,mode)
        rs=at(dp,mode);rx=rs if rs=="O" or F(rs)==A else "I"
        m=rnd(A*10**dp,mode);ff=fmt(m,dp)
        td=sa if dp>=a[1] else at(dp,3)
        add(("RD",f"{rd} {rs} {rx} {ff} {td}"),"dec","rdp",sa,dp,mode)
        nm,ns=a
        while ns and nm%10==0:nm//=10;ns-=1
        T=math.trunc(A);fr=fmt(int((A-T)*10**a[1]),a[1])
        ds=str(abs(nm));e10=len(ds)-1-ns
        ds=ds.rstrip("0") or "0"
        sci=("-" if nm<0 else "")+ds[0]+("."+ds[1:] if len(ds)>1 else "")+"e"+str(e10 if nm else 0)
        add(("UN",f"{fmt(nm,ns)} {T} {fr} {math.floor(A)} {math.ceil(A)} {rnd(A,0)} {T if -2**63<=T<2**63 else 'O'} {T if 0<=T<2**64 else 'O'} {sci} {'true' if A==T else 'false'} {fmt(-a[0],a[1])} {fmt(abs(a[0]),a[1])} {(A>0)-(A<0)}"),"dec","un",sa)
        f=frac2f(A);add("%016x"%fb(f),"dec","tof",sa)
        # from_f64: nearest at 28 dp? record only
        # parse
        t=R.choice(["","+","-"])+R.choice(["","0","007",str(R.getrandbits(R.randrange(1,110)))])+R.choice(["",".",".","."])+R.choice(["","0","50","00",str(R.getrandbits(R.randrange(1,110)))])+R.choice(["","","e5","E-7","e+30","e","e-","e0","E05","e-40","e-28","e28"])
        import re
        if re.fullmatch(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?",t):
            v=F(decimal.Decimal(t));mt=re.match(r"[+-]?\d*\.?(\d*)(?:[eE]([+-]?\d+))?",t);s=max(0,len(mt[1])-int(mt[2] or 0));r=fit(v,s,mode)
            add(("DP",None if r is None else V(r),v),"dec","parse",t,mode)
        else:add("M M","dec","parse",t,mode)
elif area=="num":
    def fv():
        k=R.randrange(7)
        if k==0:return R.getrandbits(64)
        if k==1:return fb(R.randrange(10**R.randrange(1,20))/10**R.randrange(0,20))
        if k==2:return fb(math.ldexp(R.getrandbits(R.randrange(1,53)),R.randrange(-1074,900)))
        if k==3:return R.choice([0,1,2,2**63,2**52,2**52-1,0x7fefffffffffffff,0x7ff0000000000000,0xfff0000000000000,0x7ff8000000000000,fb(1e16),fb(1e17),fb(9999999999999998.),fb(1e-4),fb(1e-5),fb(123456789012345680.)])
        if k==4:return fb(2.0**R.randrange(-1074,1024))+R.randrange(-2,3)&(2**64-1)
        if k==5:return fb(float(f"1e{R.randrange(-323,309)}"))+R.randrange(-1,2)
        return fb(R.uniform(-1e6,1e6))
    def fmt64(x):
        if x!=x:return "NaN","NaN"
        if math.isinf(x):return("inf" if x>0 else "-inf",)*2
        s=repr(abs(x));sg="-" if math.copysign(1,x)<0 else ""
        d=decimal.Decimal(s).as_tuple();ds="".join(map(str,d.digits)).rstrip("0") or "0";e=decimal.Decimal(s).adjusted() if x else 0
        return sg,ds,e
    for i in range(N):
        u=fv();x=bf(u);add(("S64",u),"num","s64",u)
        w=R.choice([R.getrandbits(32),f32b(R.uniform(-1000,1000)),f32b(float(np.float32(R.randrange(10**7)/10**R.randrange(8)))),R.randrange(5),R.randrange(1,255)<<23,(R.randrange(1,255)<<23)+R.randrange(-2,3),0x7f7fffff,0x7f800000,0x7fc00000,0x80000000]);add(("S32",w),"num","s32",w)
        d=R.choice([0,1,2,3,6,17,18,R.randrange(19)])
        x2=R.choice([x,R.randrange(-10**6,10**6)/2**R.randrange(0,20),R.randrange(1000)/8,float(f"{R.randrange(10**6)}.{R.randrange(1000):03d}5")]);
        add(("FIX",x2,d),"num","fix",fb(x2),d)
        w2=R.choice([w,f32b(R.randrange(4000)/16)]);add(("FIX32",struct.unpack('<f',struct.pack('<I',w2))[0],d),"num","fix32",w2,d)
        # parse
        k=R.randrange(8)
        if k==0:t=repr(x) if x==x and not math.isinf(x) else "1"
        elif k==1:t=f"{R.getrandbits(R.randrange(1,80))}e{R.randrange(-345,312)}"
        elif k==2: # exact midpoint f64
            m=R.getrandbits(53)|2**52;e=R.randrange(-1100,960) ;v=F(2*m+1)*F(2)**e
            with decimal.localcontext() as c:
                c.prec=3000;dd=decimal.Decimal(v.numerator)/decimal.Decimal(v.denominator);t=R.choice([str(dd),format(dd,"f"),str(dd).split("E")[0]+("" if "." in str(dd) else ".")+"0"*R.randrange(5)+"1"+("E"+str(dd).split("E")[1] if "E" in str(dd) else "")])
        elif k==3: # f32 midpoint
            y=np.float32(struct.unpack('<f',struct.pack('<I',R.randrange(0x7f7fffff)))[0]);z=np.nextafter(y,np.float32(np.inf));v=(F(float(y))+F(float(z)))/2
            with decimal.localcontext() as c:
                c.prec=300;dd=decimal.Decimal(v.numerator)/decimal.Decimal(v.denominator);t=str(dd);
                if R.random()<.6:
                    t=str(dd+decimal.Decimal(R.choice([1,-1]))*decimal.Decimal(10)**(dd.adjusted()-R.randrange(8,250)))
        elif k==4:t=R.choice(["1.7976931348623157e308","1.7976931348623158e308","1.7976931348623159e308","179769313486231580793728971405303415079934132710037826936173778980444968292764750946649017977587207096330286416692887910946555547851940402630657488671505820681908902000708383676273854845817711531764475730270069855571366959622842914819860834936475292719074168444365510704342711559699508093042880","4.9e-324","2.4703282292062327e-324","2.4703282292062328e-324","2.2250738585072011e-308","9007199254740993","9007199254740992.99999999999999999999999999999999999","0x10","1e","e5",".","",".5","5.","+1","-0","1_0"," 1","1 ","inf","nan","Infinity","-inf","NaN","1e400","1e-400","-1e400","0e999999999999999999999","1e99999999999999999999","1e-99999999999999999999","1"+"0"*400,"0."+"0"*400+"1","0."+"0"*400+"1e401","1"+"0"*400+"e-400","1e+5","1e+","1.e5",".e5","--1","+-1","1..2","1e5.5","3.4028235677973366e38","3.4028235677973365e38","3.4028234e38","1.401298464324817e-45","7.006492321624085e-46","7.006492321624086e-46"])
        elif k==5:t="%d.%de%d"%(R.getrandbits(R.randrange(1,100)),R.getrandbits(R.randrange(1,200)),R.randrange(-330,300))
        elif k==6:t="0"*R.randrange(30)+str(R.getrandbits(70))+"."+"0"*R.randrange(30)+str(R.getrandbits(60))+"0"*R.randrange(30)
        else:t="".join(R.choice("0123456789.e+-") for _ in range(R.randrange(1,8)))
        if R.random()<.2:t="-"+t
        add(("PF",t),"num","f64",t);add(("PF32",t),"num","f32",t)
        t=R.choice([str(R.randrange(-300,300)),str(R.choice([1,-1])*(2**R.choice([7,8,15,16,31,32,63,64])+R.randrange(-2,3))),"","+","-","-0","+0","+7","00000000000000000000000000012","-"+"0"*30+"5","1a","18446744073709551615x","99999999999999999999x","18446744073709551616","1 ","-9223372036854775809z",str(R.getrandbits(R.randrange(1,70)))])
        if i%3==0:t="".join(R.choice("0123456789+- _a") for _ in range(R.randrange(0,24)))
        add(("INT",t),"num","int",t)
        r=R.randrange(2,37);t=R.choice([rad(R.choice([2**64-1,2**64,2**63,-2**63,-2**63-1,2**63-1,R.getrandbits(64),-R.getrandbits(63)]),r),"".join(R.choice(D) for _ in range(R.randrange(1,20)))])
        if R.random()<.3:t=t.upper()
        if R.random()<.2:t="0"*R.randrange(30)+t
        add(("RAD",t,r),"num","rad",t,r)
        y=R.choice([R.getrandbits(64),R.randrange(2**63),2**63+R.randrange(5000),2**64-1-R.randrange(3000),(R.getrandbits(24)|2**23)*2+1<<R.randrange(39),((R.getrandbits(24)|2**23)*2+1<<R.randrange(1,39))+R.choice([-1,1]),R.randrange(100)])&(2**63-1 if R.random()<.7 else 2**64-1)
        x3=R.choice([x,R.uniform(-300,300),R.uniform(-1e5,1e5),R.uniform(-5e9,5e9),R.uniform(-2e19,2e19),math.nan,float(2**R.choice([7,8,15,16,31,32,63,64])),-float(2**R.choice([7,15,31,63]))-R.choice([0,.5,1])])
        add(("CAST",x3,y),"num","cast",fb(x3),y)
        p,q=R.choice([R.randrange(-20,20),-2**63,2**63-1,R.getrandbits(64)-2**63]),R.choice([R.randrange(1,20),-R.randrange(2,20),-2**63,2**63-1,R.getrandbits(63)+2])
        cl=lambda v:max(-2**63,min(2**63-1,v));add(f"{p//q} {p%q} {cl(p*q)} {cl(p+q)} {cl(p-q)}","num","idiv",p,q)
import re
FR=re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
def rfix(v,d,m):
    x=F(v);n=abs(x)*10**d;fl=math.floor(n);r=n-fl
    if r>F(1,2) or (r==F(1,2) and (m=="away" or fl%2)):fl+=1
    s=str(fl).zfill(d+1);return ("-" if math.copysign(1,v)<0 else "")+(s[:-d]+"."+s[-d:] if d else s)
def sci(v,d):
    sg="-" if math.copysign(1,v)<0 else ""
    if v==0:return sg+"0"+("."+"0"*d if d else "")+"e+00"
    x=F(abs(v));e=math.floor(math.log10(abs(v)))
    while x>=F(10)**(e+1):e+=1
    while x<F(10)**e:e-=1
    n=x/F(10)**(e-d);q=math.floor(n+F(1,2))
    if q>=10**(d+1):q//=10;e+=1
    s=str(q);return sg+s[0]+("."+s[1:] if d else "")+"e"+("-" if e<0 else "+")+"%02d"%abs(e)
def nf(v):return None if v==v and not math.isinf(v) else ("NaN" if v!=v else "inf" if v>0 else "-inf")
def short(s,x,ref):
    # s round trips & same digits as reference; layout
    sg="-" if math.copysign(1,x)<0 else "";dd=decimal.Decimal(ref);ds="".join(map(str,dd.as_tuple().digits)).rstrip("0") or "0";e=dd.adjusted() if x else 0
    p=e+1
    if x==0:return sg+"0.0"
    if 0<p<=16:o=(ds+"0"*(p-len(ds))+".0") if len(ds)<=p else ds[:p]+"."+ds[p:]
    elif -4<p<=0:o="0."+"0"*(-p)+ds
    elif p==17 and False:pass
    else:o=ds[0]+("."+ds[1:] if len(ds)>1 else "")+"e"+str(e)
    return sg+o
def dint(t,lo,hi,r=10):
    s=t
    if s[:1]=="+" or (s[:1]=="-" and lo<0):s=s[1:]
    if s=="" or any(c not in D[:r] for c in s.lower()):return "M"
    v=int(s,r);v=-v if t[:1]=="-" else v
    return str(v) if lo<=v<=hi else "O"
def ok(e,g):
    if not isinstance(e,tuple):
        if str(e).endswith(" H"):return g in(str(e)[:-1]+"false",)
        return str(e)==g
    k=e[0]
    if k=="P":
        q=g.split(" ");return len(q)==2 and all((a[0]=="M" and b=="M") or a==b for a,b in zip(q,e[1:]))
    if k=="V":return g=="O" if e[1] is None else g not in("O","Z","I") and F(g)==e[1]
    if k=="X":return g in("I",) if e[1] else g in("O","I")
    if k=="NZ":return g==e[1] or (set(e[1])<=set("-0.") and g==e[1].lstrip("-"))
    if k in("RD","UN"):
        z=lambda t:[ (w.lstrip("-") if set(w)<=set("-0.") else w) for w in t.split(" ")]
        return z(g)==z(e[1])
    if k=="DP":
        p,q=g.split(" ")
        o1= p=="O" if e[1] is None else p not in "OM" and F(p)==e[1]
        o2= q=="O" if e[1] is None else (q=="I" if e[1]!=e[2] else q not in "OMI" and F(q)==e[2])
        if e[1] is None and q=="I":o2=True
        return o1 and o2
    if k=="S64":
        x=bf(e[1]);n=nf(x);p=g.split(" ")
        if n:return p==[n,n]
        w=short(p[0],x,repr(x));c=w[:-2] if w.endswith(".0") else w
        return p==[w,c]
    if k=="S32":
        x=struct.unpack('<f',struct.pack('<I',e[1]))[0];n=nf(x)
        if n:return g==n
        return g==short(g,x,np.format_float_scientific(np.float32(x),unique=True))
    if k in("FIX","FIX32"):
        x,d=e[1],e[2];n=nf(x);p=g.split(" ")
        if n:return p==[n]*len(p)
        w=[rfix(x,d,"away"),format(x,f".{d}f"),sci(x,d)];t=w[0]
        if "." in t:t=t.rstrip("0").rstrip(".")
        return p==(w+[t])[:len(p)]
    if k=="PF":
        t=e[1];low=t.lower().lstrip("+-") if t[:1] in "+-" else t.lower()
        if low in("inf","infinity","nan"):return None
        if not FR.fullmatch(t):return g[0]=="M"
        return g=="%016x"%fb(float(t))
    if k=="PF32":
        t=e[1];low=t.lower().lstrip("+-") if t[:1] in "+-" else t.lower()
        if low in("inf","infinity","nan"):return None
        if not FR.fullmatch(t):return g[0]=="M"
        m=re.search("[eE]([+-]?\d+)",t)
        if m and abs(int(m[1]))>5000:v=F(0) if int(m[1])<0 or float(t)==0 else F(10)**60
        else:v=abs(F(decimal.Decimal(t)))
        if v==0:r=0
        elif v>=F(2**25-1)*F(2)**103:r=0x7f800000
        else:
            e2=max(-149,(v.numerator.bit_length()-v.denominator.bit_length())-25)
            e2=-149
            q=v.numerator.bit_length()-v.denominator.bit_length()
            for cand in(q-24,q-23,q-22):
                cand=max(cand,-149)
                n=v/F(2)**cand
                if n<2**24:e2=cand;break
            n=v/F(2)**e2;m2=round(n);r=f32b(float(F(m2)*F(2)**e2))if m2 else 0
        if t[:1]=="-":r|=1<<31
        return g=="%016x"%r
    if k=="INT":
        t=e[1];w=[dint(t,lo,hi) for lo,hi in [(0,255),(0,65535),(0,2**32-1),(0,2**64-1),(-128,127),(-2**15,2**15-1),(-2**31,2**31-1),(-2**63,2**63-1)]];p=g.split()
        return len(p)==8 and all(a==b or (a[0]=="M" and b=="M") or (b=="M" and a=="O") for a,b in zip(p,w))
    if k=="RAD":
        p=g.split();w=[dint(e[1],0,2**64-1,e[2]),dint(e[1],-2**63,2**63-1,e[2])];return all(a==b or (a[0]=="M" and b=="M") or (b=="M" and a=="O") for a,b in zip(p,w))
    if k=="CAST":
        x,y=e[1],e[2];sat=lambda lo,hi:0 if x!=x else lo if x<lo else hi if x>hi else int(x)
        w=[sat(0,255),sat(-128,127),sat(0,65535),sat(-2**15,2**15-1),sat(0,2**32-1),sat(-2**31,2**31-1),sat(0,2**64-1),sat(-2**63,2**63-1)]
        p=g.split();
        if [int(a) for a in p[:8]]!=w:return False
        def i32(v):
            v0=np.float32(np.uint64(v));return f32b(float(v0))
        with np.errstate(all="ignore"):c=np.float64(x).astype(np.float32)
        if x==x and int(p[8],16)!=int(c.view(np.uint32)):return False
        z=y if y<2**63 else 0
        return int(p[9],16)==i32(z) and int(p[10],16)==fb(float(z)) and int(p[11],16)==i32(y) and int(p[12],16)==fb(float(y)) and int(p[13])==math.isqrt(y)
p=subprocess.run(["./pr_num"],input="\n".join(c for c,_ in C)+"\n",capture_output=True,text=True);o=p.stdout.split("\n")
print(area,"rc",p.returncode,"cases",len(C),"lines",len(o)-1,p.stderr[-400:])
bad=collections.Counter()
if p.returncode and len(o)-1<len(C):print("died; bisect needed")
for (c,e),g in zip(C,o):
    try:r=ok(e,g)
    except Exception as ex:r=False;g+=f" !!{ex!r}"
    if r is False:
        key=" ".join(c.split("\t")[:2]);bad[key]+=1
        if bad[key]<=4:print("BAD",c[:300].replace("\t"," | "),"\n   got ",g[:400],"\n   want",str(e)[:400])
print("bad",dict(bad),"cnt",dict(collections.Counter(" ".join(c.split("\t")[:2]) for c,_ in C)))
