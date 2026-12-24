import sys,random,struct,re
sys.argv=['x','3','1']; 
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import cb,mp
import yfuzzgen as G
from h import *
random.seed(3)
exec(open('jsuite.py').read().split('class Obj')[0].replace('int(sys.argv[2])','6000').replace('json.load','json.load')) 
J=[b for _,b in cs]
Y=[G.gen().encode() for _ in range(8000)]
C=[(lambda x:x if random.random()<.7 else cb.mut(x))(cb.g(3)) for _ in range(6000)]
M=[(lambda x:x if random.random()<.7 else mp.mut(x))(mp.g(3)) for _ in range(6000)]
for m,f,n,L in(('ry','ye',0,Y),('rv','ye',0,Y),('rc','cd',8,C),('rm','md',0,M),('rj','jd',0,J)):
    fresh=run([(f,n,b) for b in L]); bad=0
    for i in range(0,len(L),200):
        o=run([(m,0,b''.join(struct.pack('<I',len(b))+b for b in L[i:i+200]))])[0].decode().split('\n')[:-1]
        for b,x,w in zip(L[i:i+200],o,fresh[i:i+200]):
            x=x.encode() if x.startswith('ERR') else bytes.fromhex(x)
            if x!=w: bad+=1; bad<5 and print(m,b[:200],x[:200],w[:200])
    print(m,len(L),bad)
# cursor trailing
import json
bad=0; dec=json.JSONDecoder()
def ndup(v): return v
for b,o in zip(J,run([('jc',0,b) for b in J])):
    if b'ERR' in o or len(b)>3000: continue
    try: s=b.decode('utf-8','surrogateescape').lstrip(' \t\r\n'); v,_=json.JSONDecoder(object_pairs_hook=list,parse_constant=lambda x:1/0).raw_decode(s)
    except Exception as e: bad+=1; bad<9 and print('jc acc',b[:200],o[:100],e); continue
    w=json.loads(o,object_pairs_hook=list)
    def f(v): return re.sub("[\ud800-\udfff]","\ufffd",v) if isinstance(v,str) else type(v)(f(x) for x in v) if isinstance(v,(list,tuple)) else v
    if f(w)!=f(v): bad+=1; bad<9 and print('jc dif',b[:200],o[:200])
print('jc',len(J),bad)
