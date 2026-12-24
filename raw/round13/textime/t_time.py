import random,datetime as DT,calendar,zoneinfo,importlib.resources,glob,os,sys
from tl import *
random.seed(9)
E=DT.datetime(1970,1,1)
MN,MX=-2**63,2**63-1
def civ(secs):return E+DT.timedelta(seconds=secs)
def frac(n):return ('.%09d'%n).rstrip('0') if n else ''
FM=['%Y-%m-%dT%H:%M:%S.%N','%a %A %b %B %e %y %F %T %% %q %é %','é'*31+'%Y%N%B'*4,'%','%%Y','x'*59+'%A%B','x'*61+'中%d','%中'*20+'%m']
def sf(d,n,f):
    o='';i=0
    while i<len(f):
        c=f[i]
        if c!='%' or i+1==len(f):o+=c;i+=1;continue
        k=f[i+1];i+=2
        o+={'Y':'%04d'%d.year,'y':'%02d'%(d.year%100),'m':'%02d'%d.month,'d':'%02d'%d.day,'e':'%2d'%d.day,'H':'%02d'%d.hour,'M':'%02d'%d.minute,'S':'%02d'%d.second,'N':'%09d'%n,'a':calendar.day_abbr[d.weekday()],'A':calendar.day_name[d.weekday()],'b':calendar.month_abbr[d.month],'B':calendar.month_name[d.month],'F':d.date().isoformat(),'T':'%02d:%02d:%02d'%(d.hour,d.minute,d.second),'%':'%'}.get(k,'%'+k)
    return o
Q=[]
for _ in range(60000):
    ns=random.choice([random.randint(MN,MX),random.randint(-10**18,2*10**18),random.choice([MN,MX,0,-1,1,MN+1])+random.choice([0,0,0]),random.randint(-3000,3000)*86400*10**9+random.choice([0,-1,1,999999999])])
    ns=max(MN,min(MX,ns));o=random.choice([0,random.randint(-86400,86400),random.choice([86400,-86400,86401,-86401,3600]),random.randint(-10**7,10**7)])
    Q.append((ns,o,random.choice(FM)))
r=Rep('timestamp->civil/format')
for (ns,o,f),x in zip(Q,run(['ts %d %d %s'%(a,b,h(c)) for a,b,c in Q])):
    s,n=divmod(ns,10**9);a=civ(s);b=civ(s+o)
    w='%s%sZ %s%s %s%s %s'%(a.isoformat(),frac(n),a.isoformat(),frac(n),b.isoformat(),frac(n),h(sf(b,n,f)))
    r.ck(x==w,ns,o,f,x,w)
r.done()
import re
def rfc(s):
    m=re.fullmatch(r'(\d{4})-(\d\d)-(\d\d)[Tt](\d\d):(\d\d):(\d\d)(?:\.(\d+))?(?:([Zz])|([+-])(\d\d):(\d\d))',s,re.A)
    if not m:return None
    y,mo,d,H,M,S=map(int,m.groups()[:6])
    if not(1<=mo<=12 and 1<=d<=(calendar.monthrange(y,mo)[1] if y else [31,29,31,30,31,30,31,31,30,31,30,31][mo-1]) and H<24 and M<60 and S<=60):return None
    off=0
    if m[9]:
        if int(m[10])>23 or int(m[11])>59:return None
        off=(int(m[10])*3600+int(m[11])*60)*(1 if m[9]=='+' else -1)
    if y<1600:return None
    t=calendar.timegm((y,mo,d,H,M,0))-off
    if S==60:
        if t%86400!=86340:return None
        if civ(t+60).day!=1:return None
    ns=(t+S)*10**9+int(((m[7] or '')+'0'*9)[:9])
    return ns if MN<=ns<=MX else None
C=[]
for _ in range(80000):
    d=civ(random.choice([random.randint(-9223372037,9223372036),random.randint(0,2*10**9)])) if random.random()<.9 else random.choice([civ(9223372036),civ(-9223372037)])
    s=d.strftime('%Y-%m-%d')+random.choice('TTTTt ')+d.strftime('%H:%M:%S')
    if random.random()<.15:s='%04d-%02d-%02dT23:59:%02d'%(d.year,random.choice([6,12,d.month]),random.choice([28,29,30,31]),random.choice([59,60,61]))
    if random.random()<.6:s+='.'+''.join(random.choice('0123456789') for _ in range(random.choice([1,2,3,3,6,6,9,9,9,10,12])))
    s+=random.choice(['Z','Z','z','+00:00','-00:00','+23:59','-23:59','+05:30','+24:00','+01:60','+0100','','%s%02d:%02d'%(random.choice('+-'),random.randint(0,23),random.randint(0,59))])
    if random.random()<.3:
        i=random.randint(0,len(s));c=random.choice('0129:-+.TZ /;\x00é');s=random.choice([s[:i]+c+s[i:],s[:i]+c+s[i+1:],s[:i]+s[i+1:]])
    C.append(s)
r=Rep('parse_rfc3339/parse_date')
for s,x in zip(C,run(['rfc '+h(s) for s in C])):
    w=rfc(s);f=x.split()
    r.ck((f[1]=='%d'%w if w is not None else 1) and f[0]==('ERR' if w is None else 'OK'),repr(s),x,w)
r.done()
C=[]
for _ in range(20000):
    s='%04d-%02d-%02d'%(random.choice([random.randint(0,9999),0,1900,2000,2024]),random.randint(0,13),random.randint(0,32))
    if random.random()<.1:s+='x'
    C.append(s)
r=Rep('parse_date')
for s,x in zip(C,run(['rfc '+h(s) for s in C])):
    y,m,d=int(s[:4]),int(s[5:7]),int(s[8:10]);yy=y or 2000
    ok=len(s)==10 and 1<=m<=12 and 1<=d<=calendar.monthrange(yy,m)[1]
    r.ck((' OK '+s in x)==ok and (ok or x.count('ERR')==2),s,x)
r.done()
# civil dates wide range. shift by 400y blocks
def dn(y,m,d):
    k=(y-2000)//400;return DT.date(y-400*k,m,d).toordinal()-719163+k*146097
def inv(n):
    k=(n-10957)//146097;d=DT.date.fromordinal(n-k*146097+719163);return d.year+400*k,d.month,d.day
def ys(y):return ('-' if y<0 else '')+'%04d'%abs(y)
def fd(t):return '%s-%02d-%02d'%(ys(t[0]),t[1],t[2])
Q=[]
for _ in range(60000):
    y=random.choice([random.randint(-2**31,2**31-1),random.randint(-10000,12000),random.choice([-2**31,2**31-1,0,-1,1,9999,10000])]);m=random.randint(1,12);d=random.randint(1,31)
    n=random.choice([random.randint(-1000,1000),random.randint(-10**12,10**12),random.randint(-3*10**10,3*10**10),random.choice([2**63-1,-2**63,0])])
    Q.append((y,m,d,n))
r=Rep('date arithmetic')
for (y,m,d,n),x in zip(Q,run(['date %d %d %d %d'%q for q in Q])):
    yy=2000+(y%400)
    if d>calendar.monthrange(yy,m)[1]:r.ck(x=='ERR',y,m,d,x);continue
    k=dn(y,m,d)
    def lim(t):return fd(t) if -2**31<=t[0]<2**31 else 'N'
    q=(y*12+m-1+n);ny,nm=q//12,q%12+1
    am=lim((ny,nm,min(d,calendar.monthrange(2000+ny%400,nm)[1])))
    wd=(k+3)%7
    f='|'.join([ys(y),'%02d'%(y%100),'%02d'%m,'%02d'%d,'%2d'%d,calendar.day_abbr[wd],calendar.day_name[wd],calendar.month_abbr[m],calendar.month_name[m],fd((y,m,d)),'01:02:03','000000004','%','%q','é%é'])
    w='OK %s %d %s %s %s %s %s'%(fd((y,m,d)),k,calendar.day_abbr[wd],fd((y,m,d)),lim(inv(k+n)),am,h(f))
    r.ck(x==w,y,m,d,n,x,w)
r.done()
