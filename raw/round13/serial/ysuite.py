import os,glob
from h import *
root=B+'corpus/yaml-test-suite-data-2022-01-17'
dirs=[]
for r,d,f in os.walk(root):
    if 'in.yaml' in f and '/name/' not in r and '/tags/' not in r: dirs.append(r)
dirs.sort()
c=[open(d+'/in.yaml','rb').read() for d in dirs]
ev=run([('ye',0,x) for x in c]); em=run([('ym',0,x) for x in c]); ec=run([('yc',0,x) for x in c])
ok=bad=0
for d,x,e in zip(dirs,c,ev):
    err=os.path.exists(d+'/error'); want=open(d+'/test.event','rb').read()
    if err: good=e.startswith(b'ERR')
    else: good=e.strip()==want.strip()
    if good: ok+=1
    else: bad+=1; print('BAD',d[len(root):],err,x[:200],'\n got',e[:400],'\nwant',want[:400])
print('events',ok,bad)
import re
def norm(e):
    e=re.sub(rb'^=VAL(.*?) ([:\'"|>])(.*)$',lambda m:b'=VAL'+m[1]+(b' :' if m[2]==b':' else b' "')+m[3],e,flags=re.M)
    return e.replace(b' {}',b'').replace(b' []',b'').replace(b'+DOC ---',b'+DOC').replace(b'-DOC ...',b'-DOC')
for nm,E in(('emit',em),('canon',ec)):
    r=run([('ye',0,x) for x in E]); n=0;b=0
    for d,x,e,m,e2 in zip(dirs,c,ev,E,r):
        if e.startswith(b'ERR'): continue
        n+=1
        if norm(e)!=norm(e2): b+=1; print(nm,'RT',d[len(root):],x[:200],'\n emitted',m[:300],'\n ev1',e[:300],'\n ev2',e2[:300])
    print(nm,n,b)
