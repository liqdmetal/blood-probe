import random,sys,datetime as DT,zoneinfo,io,subprocess,os
from tl import *
import tzdata
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 11)
base=os.path.join(os.path.dirname(tzdata.__file__),'zoneinfo')
names=[n for n in open(os.path.join(os.path.dirname(tzdata.__file__),'zones')).read().split()]
E=DT.datetime(1970,1,1,tzinfo=DT.timezone.utc)
def go(dirn,names,label):
    r=Rep(label+' offset_at');r2=Rep(label+' resolve_local');rp=Rep(label+' parse')
    for n in names:
        p=os.path.join(dirn,n)
        if not os.path.isfile(p):continue
        raw=open(p,'rb').read()
        if raw[:4]!=b'TZif':continue
        z=zoneinfo.ZoneInfo.from_file(io.BytesIO(raw))
        def off(u):
            d=(E+DT.timedelta(seconds=u)).astimezone(z);return int(d.utcoffset().total_seconds()),d.tzname(),1 if d.dst() else 0
        # transitions: find by scan
        U=[]
        lo=int((DT.datetime(1850,1,1)-DT.datetime(1970,1,1)).total_seconds());hi=int((DT.datetime(2150,1,1)-DT.datetime(1970,1,1)).total_seconds())
        tr=[]
        prev=lo;po=off(lo)
        for u in range(lo,hi,86400*20):
            o=off(u)
            if o!=po:
                a,b=prev,u
                while b-a>1:
                    m=(a+b)//2
                    if off(m)==po:a=m
                    else:b=m
                tr.append(b)
                po=off(b)
                if po!=o:
                    a=b;b=u
                    while b-a>1:
                        m=(a+b)//2
                        if off(m)==po:a=m
                        else:b=m
                    tr.append(b);
            prev=u;po=o
        tl=tr if len(tr)<60 else random.sample(tr,60)
        us=[random.randint(lo,hi) for _ in range(20)]+[t+d for t in tl for d in(-1,0,1)]
        Ls=[random.randint(lo,hi) for _ in range(20)]
        for t in tl:
            a=off(t-1)[0];b=off(t)[0]
            Ls+=[t+a-1,t+a,t+b-1,t+b,t+(a+b)//2,t+a+random.randint(-4000,4000)]
        o=run(['tz %s %s'%(raw.hex(),' '.join(['u%d'%u for u in us]+['l%d'%x for x in Ls]))],exe='pr_tp')[0]
        rp.ck(o.startswith('OK'),n,o[:200])
        if not o.startswith('OK'):continue
        f=o.split()[1:]
        for u_,g in zip(us,f):
            w=off(u_);s,d,ab=g.split(',');r.ck(int(s)==w[0] and ab==w[1],n,u_,E+DT.timedelta(seconds=u_),g,w)
        for L_,g in zip(Ls,f[len(us):]):
            cand=sorted({L_-o2 for o2 in {off(L_+k)[0] for k in range(-100000,100001,3000)}|{off(t+q)[0] for t in tr if abs(t-L_)<200000 for q in(-1,0)}})
            m=[c for c in cand if c+off(c)[0]==L_]
            G=[int(x.split(',')[0]) for x in g[2:].split(':')[:2]]
            if len(m)==1:ok=g[0]=='U' and L_-G[0]==m[0]
            elif len(m)==0:
                t=[t for t in tr if t+off(t-1)[0]<=L_<t+off(t)[0]]
                ok=g[0]=='G' and len(t)>=1 and G==[off(t[0]-1)[0],off(t[0])[0]] and int(g.split(':')[-1])==G[1]-G[0]
            else:ok=g[0]=='A' and [L_-G[0],L_-G[1]]==[m[0],m[-1]]
            r2.ck(ok,n,L_,g,[off(c) for c in m])
    rp.done();r.done();r2.done()
go(base,names if len(sys.argv)<3 else random.sample(names,40),'tzdata')
if os.path.isdir('/usr/share/zoneinfo'):
    go('/usr/share/zoneinfo',random.sample(names,60),'system')
# synthetic footers: v2 files with no transitions
import struct
def tzf(footer):
    b=lambda v:b'TZif'+v+b'\0'*15
    v1=b(b'3')+struct.pack('>6I',0,0,0,0,1,4)+struct.pack('>iBB',0,0,0)+b'UTC\0'
    return v1+v1+b'\n'+footer.encode()+b'\n'
def rnd():
    s=random.choice(['EST5','<+03>-3','AAA-5:30','XYZ12','LMT0:01:15','<-04>4','CET-1','NZST-12','IST-1','ABC+3'])
    if random.random()<.1:return s
    s+=random.choice(['EDT','<-02>-1','DST','<+0545>-5:45','DDD-2:30','GMT0'])
    def ru():
        k=random.random()
        d='M%d.%d.%d'%(random.randint(1,12),random.randint(1,5),random.randint(0,6)) if k<.6 else 'J%d'%random.randint(1,365) if k<.8 else '%d'%random.randint(0,365)
        return d+random.choice(['','/0','/2','/3:30','/24','/26','/-1','/1:02:03','/-12:30','/100'])
    return s+','+ru()+','+ru()
r=Rep('posix footer');N=0
for _ in range(1500):
    ft=rnd();raw=tzf(ft)
    try:z=zoneinfo.ZoneInfo.from_file(io.BytesIO(raw))
    except Exception as e:continue
    us=[random.randint(0,4102444800) for _ in range(40)]
    y=random.randint(1972,2090)
    us+=[int((DT.datetime(y,1,1)-DT.datetime(1970,1,1)).total_seconds())+random.randint(-86400,86400) for _ in range(20)]
    o=run(['tz %s %s'%(raw.hex(),' '.join('u%d'%u for u in us))],exe='pr_tp')[0]
    if not o.startswith('OK'):r.ck(False,ft,o[:100]);continue
    for u_,g in zip(us,o.split()[1:]):
        # compute expected directly (own evaluator)
        d=(E+DT.timedelta(seconds=u_)).astimezone(z);w=(int(d.utcoffset().total_seconds()),d.tzname())
        s,dd,ab=g.split(',');r.ck((int(s),ab)==w,ft,u_,E+DT.timedelta(seconds=u_),g,w)
r.done()
