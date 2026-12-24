import sys,random,yaml
from h import *; from ysem import *
import yfuzzgen as G
seed=int(sys.argv[1]); N=int(sys.argv[2]); random.seed(seed)
A=['a','b',' ','  ','\n','\n\n','\t',':',': ','#',' #','-','- ','?','? ','"',"'",'\\','%','@','`','|','>','&','*','!','[',']','{','}',',','é','\u2028','\u2029','\x85','\xa0','\ufeff','\x07','\x00','\x7f','\x9f','😀','\r','\r\n','~','null','true','No','1','0x1','.5','1e3','.inf','---','...','--- ','=','<<','','\ud7ff','\ue000','\ufffd']
def s():
    return ''.join(random.choice(A) for _ in range(random.randint(0,5)))
def q(x):
    o='"'
    for ch in x:
        if ch in '"\\': o+='\\'+ch
        elif ch.isalnum() and ch.isascii() or ch in ' :#-?': o+=ch
        elif ord(ch)<256: o+='\\x%02x'%ord(ch)
        elif ord(ch)<65536: o+='\\u%04x'%ord(ch)
        else: o+='\\U%08x'%ord(ch)
    return o+'"'
def node(d):
    r=random.random()
    p=random.choice(['']*8+['&a ','!t ','!!str ','&b !!int ','! ','!<tag:x,2:y> ','!e%21 '])
    if d<=0 or r<.45: return p+(q(s()) if random.random()<.8 else random.choice(['*a','plain','1','null','~','a b']) if not p else 'x')
    if r<.7: return p+'['+', '.join(node(d-1) for _ in range(random.randint(0,3)))+']'
    return p+'{'+', '.join('? '+node(d-1)+' : '+node(d-1) for _ in range(random.randint(0,3)))+'}'
cs=[]
for _ in range(N):
    if random.random()<.6: cs.append('--- '+node(random.randint(0,4))+'\n'+('...\n--- '+node(1) if random.random()<.1 else ''))
    else: cs.append(G.gen())
e1=[x.decode() for x in run([('ye',0,c.encode()) for c in cs])]
print('parsed ok',sum(not e.startswith('ERR') for e in e1),len(cs))
for m in('ym','yc'):
    em=run([(m,0,c.encode()) for c in cs])
    e2=[x.decode() for x in run([('ye',0,c) for c in em])]
    js=G.js(em)
    bad=0;jb=0
    for c,a,t,b,j in sorted(zip(cs,e1,em,e2,js),key=lambda z:len(z[0])):
        A1=sem(a)
        if A1 is None: continue
        if sem(b)!=A1:
            bad+=1
            if bad<9: print(m,'BAD',repr(c),'\n  em',t[:300],'\n  e1',a[:300].encode(),'\n  e2',b[:300].encode())
        elif sem(j)!=A1 and 'unique' not in j and 'more than' not in j:
            jb+=1
            if jb<9: print(m,'JS',repr(c),'\n  em',t[:300],'\n  e1',a[:300].encode(),'\n  js',j[:300].encode())
    print(m,'bad',bad,'jsbad',jb)
