import random,sys,struct,re,json
import numpy as np
from h import *
random.seed(int(sys.argv[1]))
def g():
    r=random.random()
    if r<.2: s=str(random.randint(0,10**random.randint(1,30)))
    elif r<.35: s=str(random.choice([2**63,2**64,2**53,2**31,2**24])+random.randint(-3,3))+random.choice(['','','.0','e0','.5','0'])
    elif r<.6: s='%s%se%d'%(random.randint(0,99),random.choice(['','.%0*d'%(random.randint(1,25),random.randint(0,10**10))]),random.choice([random.randint(-350,320),random.randint(-30,30),10**9,-10**9,99999999999999999999,-99999999999999999999]))
    elif r<.8:
        b=random.getrandbits(64); f=struct.unpack('<d',struct.pack('<Q',b))[0]
        s=repr(abs(f)) if f==f and abs(f)!=float('inf') else '0'
    elif r<.9:
        # halfway
        from decimal import Decimal,getcontext
        getcontext().prec=1200
        b=random.getrandbits(63)
        if b>=0x7fe0000000000000: b>>=2
        if random.random()<.3: b=random.getrandbits(random.randint(1,54))
        a,c=(struct.unpack('<d',struct.pack('<Q',x))[0] for x in(b,b+1)); m=(Decimal(a)+Decimal(c))/2
        s=('%f' if abs(m)>1 else '%s')%m if 0 else format(m,'e').replace('E','e')
        if random.random()<.5: i=s.index('e'); s=s[:i]+(random.choice('01') if '.' in s else '')+s[i:]
    else:
        b=random.getrandbits(31); f=np.frombuffer(struct.pack('<I',b),dtype='<f4')[0]; s=str(f) if np.isfinite(f) else '1'
        s=repr(float(f)) if np.isfinite(f) else '1'
        if random.random()<.5 and np.isfinite(f):
            h=np.nextafter(f,np.float32(np.inf))
            if np.isfinite(h): s=repr((float(f)+float(h))/2)
    return ('-' if random.random()<.4 else '')+s
from fractions import Fraction
def f32(s):
    # exact round of decimal to f32
    m=re.match(r'(-?)(\d+)(?:\.(\d+))?(?:[eE]([-+]?\d+))?$',s); e=int(m[4] or 0); dig=int(m[2]+(m[3] or '')); e-=len(m[3] or '')
    if dig==0: v=0.0
    elif e>400: v=float('inf')
    elif e<-1500: v=0.0
    else:
        x=Fraction(dig)*Fraction(10)**e
        c=np.float32(float(s.lstrip('-')) if 1 else 0)
        best=None
        with np.errstate(all='ignore'):
            cand=[c,np.nextafter(c,np.float32(0)),np.nextafter(c,np.float32(np.inf))]
        if x>=Fraction(2)**128-Fraction(2)**103: v=float('inf')
        else:
            cand=[q for q in cand if np.isfinite(q)] or [np.float32(3.4028234663852886e38)]
            v=float(min(cand,key=lambda q:(abs(Fraction(float(q))-x),struct.unpack('<I',struct.pack('<f',float(q)))[0]&1)))
    return -v if m[1] else v
S=[g() for _ in range(40000)]+['-0','0','-0.0','0e0','-0e5','1.0','1e2','9223372036854775807.0','18446744073709551615','18446744073709551616','-9223372036854775808','-9223372036854775809','-1','1e-400','-1e-400','1e400']
S=[re.sub(r'^(-?)0+(\d)',r'\1\2',s) for s in S]
S=[s for s in S if re.match(r'-?(0|[1-9]\d*)(\.\d+)?([eE][-+]?\d+)?$',s)]
o=run([('jn',0,s.encode()) for s in S]); cnt={}
for s,x in zip(S,o):
    d=dict(p.split('=') for p in x.decode().split()); f=float(s)
    w={'f':str(struct.unpack('<Q',struct.pack('<d',f))[0]) if abs(f)!=float('inf') else 'E'}
    w['cf']=w['f']
    q=f32(s); w['g']='E' if abs(q)==float('inf') else str(struct.unpack('<I',struct.pack('<f',q))[0])
    isint=re.match(r'-?\d+$',s)
    if isint:
        v=int(s); w['i']=w['ci']=str(v) if -2**63<=v<2**63 else 'E'; w['u']=w['cu']=str(v) if 0<=v<2**64 else 'E'
    for k in w:
        if w[k]!=d[k]:
            cnt[k]=cnt.get(k,0)+1
            if cnt[k]<6: print(k,s[:200],'want',w[k],'got',d[k])
    if not isint:
        for k in('i','u','ci','cu'):
            if d[k]!='E':
                cnt['X'+k]=cnt.get('X'+k,0)+1
                if cnt['X'+k]<4: print(k,s[:60],d[k])
print(len(S),cnt)
# encode
F=[random.getrandbits(64) for _ in range(40000)]+[0,1<<63,0x7ff0000000000000,0x7ff8000000000000,0x4340000000000000,0x444b1ae4d6e2ef50]+[struct.unpack('<Q',struct.pack('<d',float(random.randint(0,10**random.randint(1,22)))*10.0**random.randint(-8,2)))[0] for _ in range(20000)]
bad=0; maxl=0
for i in range(0,len(F),1000):
    c=F[i:i+1000]; r=run([('je',0,b''.join(struct.pack('<Q',x) for x in c))])[0].decode().split('\n')
    for x,l in zip(c,r):
        a,b=l.split(' '); f=struct.unpack('<d',struct.pack('<Q',x))[0]; g_=struct.unpack('<f',struct.pack('<I',x&0xffffffff))[0]
        ok=(a=='null') if f!=f or abs(f)==float('inf') else (struct.pack('<d',float(json.loads(a)))==struct.pack('<d',f) and len(re.sub(r'\D','',a.split('e')[0]).strip('0'))<=len(re.sub(r'\D','',repr(f).split('e')[0]).strip('0')))
        ok2=(b=='null') if g_!=g_ or abs(g_)==float('inf') else (struct.pack('<f',f32(json.dumps(json.loads(b)) if 0 else b))==struct.pack('<f',g_))
        if not(ok and ok2): bad+=1; bad<10 and print('enc',f,a,g_,b)
print('enc',len(F),bad)
D=['[%s]'%s for s in S[:20000]]
for m in('jd','jD','jy'):
    r=run([(m,20,s.encode()) for s in D]); bad=0
    for s,x in zip(D,r):
        x=x.decode()
        try: y=json.loads(x)[0]
        except Exception as e: y=x
        z=json.loads(s)[0]
        if not (isinstance(y,(int,float)) and (y==z or float(y)==float(z)) and str(float(y))[0]==str(float(z))[0] and not(isinstance(z,int) and y!=z)):
            bad+=1; bad<9 and print(m,s[:100],x[:100])
    print(m,len(D),bad)
