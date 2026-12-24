import sys,random,re,io,contextlib
sys.argv=['x','8','1']
with contextlib.redirect_stdout(io.StringIO()): import cb,mp
from h import *
random.seed(8)
from collections import Counter
for m,G,names in (('qC',cb,['val','doc','skip','s1','sN','dval','ddoc','dskip','ds1','dsN']),('qM',mp,['val','doc','value','f1','fN'])):
    cs=[]
    for _ in range(12000):
        x=G.g(random.randint(0,4)); x=x if random.random()<.9 else G.mut(x)
        n=random.choice([0,1,2,3,4,50])*10**6+random.choice([0,1,2,3,5,8,999])*1000+random.choice([0,1,2,3,999,999])
        cs.append((n,x))
    o=run([(m,n,x) for n,x in cs]); acc=Counter(); msg=Counter(); shown=Counter()
    for (n,x),r in sorted(zip(cs,o),key=lambda z:len(z[0][1])):
        p=r.decode().split(';')[:-1]; a=[q=='ok' for q in p]
        half=5
        for grp in (range(0,5),range(5,10)) if m=='qC' else (range(5),):
            g=[a[i] for i in grp]
            if len(set(g))>1:
                k=(m,tuple(names[i] for i in grp if not a[i])); acc[k]+=1
                if shown[k]<3: shown[k]+=1; print('ACC',k,n,x.hex()[:120],[p[i] for i in grp])
            elif not g[0]:
                e=[p[i] for i in grp]
                if len(set(e))>1:
                    k=(m,'msg'); msg[k]+=1
                    if shown[k]<4: shown[k]+=1; print('MSG',n,x.hex()[:120],e)
    print(m,len(cs),dict(acc),dict(msg))
# depth model for cbor
bad=0
for d in (1,2,3,64):
    for w in (b'\x81',b'\xa1\x00',b'\xc1',b'\x9f'):
        for k in (d-1,d,d+1):
            x=w*k+b'\x00'+(b'\xff'*k if w==b'\x9f' else b''); r=run([('qC',d*10**6+999999,x)])[0]
            if (r.count(b'ok;')==10)!=(k<=d): print('depth',d,w,k,r[:150])
        r=None
for d in (1,2,127,128):
    for w,c in ((b'[',b']'),(b'{"a":',b'}')):
        for k in (d-1,d,d+1):
            x=w*k+b'1'+c*k; r=run([('qJ',d,x)])[0].split(b';')[:-1]
            if len(set(r))>1 or (r[0]==b'ok')!=(k<=d): print('json depth',d,w,k,r)
    for w in (b'\x91',b'\x81\x01'):
        for k in (d-1,d,d+1):
            r=run([('qM',d*10**6+999999,w*k+b'\x01')])[0].split(b';')[:-1]
            if len(set(r))>1 or (r[0]==b'ok')!=(k<=d): print('mp depth',d,w,k,r)
