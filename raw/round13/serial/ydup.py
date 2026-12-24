import random,sys
from h import *; from ysem import *
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
P=['1','0x1','+1','01','0o1','1.0','1e0','10e-1','2','a','A','~','null','Null','','true','True','.inf','.Inf','+.inf','-.inf','.nan','.NaN','0','-0','0.0','-0.0','18446744073709551616','0x10000000000000000','1e400','0b1','00','0x01','1.50','1.5','-1','-0x1','12e03','12000.0']
T=['']*8+['!!str ','!!int ','!!float ','!t ','! ','!!null ','!!bool ']
def fl(s):
    if s.lower().endswith('.inf'): return float(s.replace('.','').lower())
    if s.lower()=='.nan': return 'nan'
    v=float(s); return v
def canon(tag,plain,s):
    t=tag.strip()
    if t=='':
        if not plain: return ('s',s)
        r=res(s); return (r[0],r[1] if len(r)>1 else None)
    if t in('!!str','!'): return ('s',s)
    r=res(s); r=(r[0],r[1] if len(r)>1 else None)
    if t=='!!int' and r[0]=='i': return r
    if t=='!!null' and r[0]=='null': return r
    if t=='!!bool' and r[0]=='b': return r
    if t=='!!float' and r[0] in 'if' and r[0]!='null' and not s.startswith('0x') and not s.startswith('0o'):
        return ('f',fl(s) if r[0]=='f' else float(r[1]))
    return ('T',t,s)
def key(d):
    r=random.random()
    if d and r<.12: 
        L=[key(0) for _ in range(random.randint(0,2))]; return '['+', '.join(x[0] or '~' for x in L)+']',('L',tuple(x[1] if x[0] else ('null',None) for x in L))
    if d and r<.24:
        n=random.randint(0,2); K=random.sample(['p','q','1',"'1'"],n); V=[key(0) for _ in K]
        return '{'+', '.join('? '+k+' : '+(v[0] or '~') for k,v in zip(K,V))+'}',('M',frozenset(((('i',1) if k=='1' else ('s',k.strip("'"))),v[1] if v[0] else ('null',None)) for k,v in zip(K,V)))
    s=random.choice(P); t=random.choice(T); q=random.random()<.25
    return (t+('"'+s+'"' if q else s)).rstrip() if not(t and not s and not q) else t+'""',canon(t,not q,s)
def eq(a,b):
    return a==b
cs=[];W=[]
for _ in range(N):
    n=random.randint(2,4) if random.random()<.93 else random.randint(17,40)
    ks=[key(1) for _ in range(n)]
    al=random.random()<.2
    pre=''
    if al: i=random.randrange(n); pre='- &x '+(ks[i][0] if ks[i][0] else '~')+'\n'; ks[i]=('*x',ks[i][1])
    cs.append(pre+'- {'+', '.join('? '+k+' : v' for k,_ in ks)+'}\n' if random.random()<.5 or al and 0 else (pre+'-\n'+''.join('  ? '+k+'\n  : v\n' for k,_ in ks)))
    W.append(len({repr(k) if 'nan' in repr(k) else k for _,k in ks})!=n)
o=run([('yd',0,c.encode()) for c in cs]); bad=0;n=0
for c,w,x in sorted(zip(cs,W,o),key=lambda z:len(z[0])):
    if x.startswith(b'ERR') and b'Duplicate' not in x: print('??',c,x) if n<3 else 0; n+=1; continue
    if x.startswith(b'ERR')!=w: bad+=1; bad<14 and print(repr(c),'dup' if w else 'uniq',x[:70])
print(N,'dups',sum(W),'other',n,'bad',bad)
import time
for depth in(10,20,30,60):
    s='- &a0 [x, y]\n'+''.join(f'- &a{i} [*a{i-1}, *a{i-1}]\n' for i in range(1,depth))+f'- ? *a{depth-1}\n  : 1\n  ? *a{depth-2}\n  : 2\n  ? [*a{depth-2}, *a{depth-2}]\n  : 3\n'
    t=time.time(); r=run([('yd',0,s.encode())]); print(depth,round(time.time()-t,3),r[0][:80] if r[0] else r)
