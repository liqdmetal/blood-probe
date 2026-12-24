import random,datetime as DT,zoneinfo,os,tzdata,io,calendar
from tl import *
random.seed(5)
E=DT.datetime(1970,1,1)
MON='JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split();DOW='SUN MON TUE WED THU FRI SAT'.split()
B=[(0,59),(0,23),(1,31),(1,12),(0,7)]
def field(i):
    lo,hi=B[i];nm={3:(MON,1),4:(DOW,0)}.get(i)
    def v(x):
        if nm and random.random()<.3 and 0<=x-nm[1]<len(nm[0]):return random.choice([str.upper,str.lower,str.title])(nm[0][x-nm[1]])
        return ('0' if random.random()<.03 else '')+str(x)
    def it():
        k=random.random();a=random.randint(lo,hi);b=random.randint(lo,hi)
        if random.random()<.97:a,b=min(a,b),max(a,b)
        s='*' if k<.3 else v(a) if k<.65 else v(a)+'-'+v(b)
        if random.random()<.3:s+='/'+str(random.choice([1,2,3,5,7,15,32,40,random.randint(0,99)]))
        if random.random()<.02:s=random.choice(['','-','60','32','8','a','1-','*/','*-3','/2','1//2','SUNN'])
        return s
    if random.random()<.35:return '*'
    return ','.join(it() for _ in range(random.choice([1,1,1,2,3])))
def pf(s,i):
    lo,hi=B[i];out=set()
    names=dict(zip(MON,range(1,13))) if i==3 else dict(zip(DOW,range(7))) if i==4 else {}
    def val(t):
        if t.upper() in names:return names[t.upper()]
        if not(t.isascii() and t.isdigit()):raise ValueError
        x=int(t)
        if not lo<=x<=hi:raise ValueError
        return x
    for p in s.split(','):
        r,sl,st=p.partition('/')
        if sl:
            if not st.isdigit() or int(st)==0:raise ValueError
            step=int(st)
        else:step=1
        if r=='*':a,b=lo,(6 if i==4 else hi)
        elif '-' in r:
            a,b=r.split('-');a,b=val(a),val(b)
            if a>b:raise ValueError
        else:
            a=val(r);b=a if not sl else (6 if i==4 and a<7 else hi)
        out|=set(range(a,b+1,step))
    if i==4:out={x%7 for x in out}
    return out,s[0]=='*'
def parse(e):
    f=e.split()
    if len(f)!=5:raise ValueError
    p=[pf(x,i) for i,x in enumerate(f)]
    m,h_,d,mo,w=[x[0] for x in p];AND=p[2][1] or p[4][1]
    def day(dt):
        a=dt.day in d;b=(dt.weekday()+1)%7 in w
        return dt.month in mo and ((a and b) if AND else (a or b))
    if AND and not any(x<=(29 if k==2 else calendar.monthrange(2001,k)[1]) for k in mo for x in d):raise ValueError
    return sorted(m),sorted(h_),day
def nxt(P,t,n):
    m,h_,day=P;out=[];d=t.replace(hour=0,minute=0,second=0,microsecond=0);c=0
    while len(out)<n and c<15000:
        if day(d):
            for a in h_:
                for b in m:
                    x=d+DT.timedelta(hours=a,minutes=b)
                    if x>t:
                        out.append(x)
                        if len(out)==n:return out
        d+=DT.timedelta(days=1);c+=1
    return out
Q=[(' '.join(field(i) for i in range(5)),random.randint(-5*10**9,7*10**9),random.choice([0,0,19800,-3600,random.randint(-86400,86400)]),random.randint(0,10**9-1)*random.choice([0,1])) for _ in range(12000)]
Q=[(e,t-t%60 if random.random()<.3 else t,o,n) for e,t,o,n in Q]
r=Rep('cron parse/next');rs=Rep('cron show');nok=0;odd=[]
for (e,t,o,n),x in zip(Q,run(['cron %s %d %d 8'%(h(e),t*10**9+n,o) for e,t,o,n in Q],exe='pr_tp')):
    try:P=parse(e)
    except ValueError:r.ck(x[:3]=='ERR',e,x);continue
    if x[:3]=='ERR':r.ck(False,e,x);continue
    nok+=1
    loc=E+DT.timedelta(seconds=t+o)
    w=[int((a-E).total_seconds()-o)*10**9 for a in nxt(P,loc,8)]
    f=x.split();i=f.index('N')
    U=list(map(int,f[4:i]));NN=[y.split('/') for y in f[i+1:]]
    r.ck(U==w or (len(w)<8 and U[:len(w)]==w),e,t,o,n,'got',U,'want',w)
    r.ck([int(a) for a,_ in NN]==U and all(b=='1' for _,b in NN),'next!=upcoming',e,t,o,x)
    rs.ck(f[2]=='true',e,us(f[1]))
r.done();rs.done();print('accepted',nok)
# zones
base=os.path.join(os.path.dirname(tzdata.__file__),'zoneinfo')
zs=['America/New_York','Europe/London','Australia/Lord_Howe','Asia/Kathmandu','America/Sao_Paulo','Africa/Cairo','Pacific/Apia','America/St_Johns','Asia/Tehran','Europe/Dublin','America/Havana','Antarctica/Troll']
Z={z:open(os.path.join(base,z),'rb').read() for z in zs};ZI={z:zoneinfo.ZoneInfo.from_file(io.BytesIO(Z[z])) for z in zs}
def off(z,u):return int((E.replace(tzinfo=DT.timezone.utc)+DT.timedelta(seconds=u)).astimezone(ZI[z]).utcoffset().total_seconds())
TR={}
for z in zs:
    TR[z]=[]
    p=None
    for u in range(631152000,1900000000,86400):
        o=off(z,u)
        if p is not None and o!=p:
            a,b=u-86400,u
            while b-a>1:
                m=(a+b)//2
                if off(z,m)==p:a=m
                else:b=m
            TR[z].append(b)
        p=o
Q=[]
for _ in range(2500):
    z=random.choice([q for q in zs if TR[q]]);t=random.choice(TR[z])
    e=random.choice(['%d %d * * *'%(random.choice([0,15,30,59]),random.randint(0,4)),'*/30 * * * *','0 0 * * *','*/%d %s * * *'%(random.choice([10,20,45]),random.choice(['*','0-3','1,2','23'])),'5 */2 * * *','30 2 * * 0','59 23 * * *'])
    Q.append((e,z,t+random.choice([-3600,-7200,-1,0,1,1799,3600,-86400,-1800,random.randint(-90000,90000)]),random.randint(0,1),random.randint(0,2)))
r=Rep('cron zone')
def zref(e,z,at,n,gp,fp):
    P=parse(e);m,h_,day=P;ev=set()
    LO=at-90000;HI=at+86400*4
    trs=[t for t in TR[z] if LO-90000<t<HI+90000]
    offs={off(z,LO-90000),off(z,HI+90000)}|{off(z,t) for t in trs}|{off(z,t-1) for t in trs}
    d=E+DT.timedelta(seconds=at)-DT.timedelta(days=2);d=d.replace(hour=0,minute=0,second=0,microsecond=0)
    for k in range(8):
        if day(d):
            for a in h_:
                for b in m:
                    L_=int((d-E).total_seconds())+a*3600+b*60
                    us_=sorted({L_-o for o in offs if off(z,L_-o)==o})
                    if not us_:
                        if gp:
                            tt=[t for t in trs if t+off(z,t-1)<=L_<t+off(z,t)]
                            if tt:ev.add(tt[0])
                    elif fp==0:ev.add(us_[0])
                    elif fp==1:ev.add(us_[-1])
                    else:ev|=set(us_)
        d+=DT.timedelta(days=1)
    return sorted(x for x in ev if x>at)[:n]
for (e,z,at,g,f),x in zip(Q,run(['cronz %s %s %d 5 %d %d'%(h(e),Z[z].hex(),at*10**9,g,f) for e,z,at,g,f in Q],exe='pr_tp')):
    w=zref(e,z,at,5,g,f);got=[int(y)//10**9 for y in x.split()[1:] if y!='N']
    r.ck(got[:len(w)]==w,e,z,at,E+DT.timedelta(seconds=at),'gap',g,'fold',f,'got',got,'want',w)
r.done()
