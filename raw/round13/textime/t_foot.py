import random,io,os,time,datetime as DT,struct
from tl import *
random.seed(21);E=DT.datetime(1970,1,1,tzinfo=DT.timezone.utc)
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
    os.environ['TZ']=ft;time.tzset()
    us=[random.randint(0,4102444800) for _ in range(40)]
    y=random.randint(1972,2090)
    us+=[int((DT.datetime(y,1,1)-DT.datetime(1970,1,1)).total_seconds())+random.randint(-86400,86400) for _ in range(20)]
    o=run(['tz %s %s'%(raw.hex(),' '.join('u%d'%u for u in us))],exe='pr_tp')[0]
    if not o.startswith('OK'):r.ck(False,ft,o[:100]);continue
    for u_,g in zip(us,o.split()[1:]):
        # compute expected directly (own evaluator)
        t=time.localtime(u_);w=(t.tm_gmtoff,t.tm_zone)
        s,dd,ab=g.split(',');r.ck((int(s),ab)==w,ft,u_,E+DT.timedelta(seconds=u_),g,w)
r.done()
