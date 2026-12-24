import sys,random,re,io,contextlib
sys.argv=['x','8','1']
with contextlib.redirect_stdout(io.StringIO()): import cb,mp
import yfuzzgen as G
from h import *
random.seed(21)
cs=[]
for _ in range(12000):
    x=mp.mut(mp.g(random.randint(0,4))); cs.append((random.choice([1,2,3,50])*10**6+random.choice([1,2,5,999])*1000+random.choice([1,3,999]),x))
c=0
for (n,x),r in zip(cs,run([('qM',n,x) for n,x in cs])):
    p=r.decode().split(';')[:-1]
    if len({q=='ok' for q in p})>1 and x and 'Trailing' not in p[0]: c+=1; c<5 and print(n,x.hex(),p)
print('mp lim',c)
# yaml bytes validity
fr=[b'\xff',b'\xc3',b'\xc3\xa9',b'\xed\xa0\x80',b'\xf4\x90\x80\x80',b'\xf0\x9f\x98\x80',b'\xc0\x80',b'\xe2\x80\xa8',b'\xc2\x85',b'\xc2\x80',b'\xc2\x9f',b'\xc2\xa0',b'\x7f',b'\x01',b'\x1b',b'\xef\xbf\xbe',b'\xef\xbf\xbf',b'\xef\xbf\xbd',b'\xef\xbb\xbf',b'\xee\x80\x80',b'\xf0\x9f\xbf\xbf',b'\xf4\x8f\xbf\xbf',b'\x00',b'\x08',b'\x0b',b'\x0c']
cs=[]
for _ in range(8000):
    pre=random.choice([b'a: ',b'- "',b"'",b'# c ',b'|\n x',b'>\n x',b'[a, ',b'','- "é'.encode()])+b'b'*random.randint(0,40); s=random.choice(fr); post=b'c'*random.randint(0,40)+{b'- "':b'"',b"'":b"'",b'[a, ':b']','- "é'.encode():b'"'}.get(pre.rstrip(b'b'),b'')+b'\n'
    cs.append((s,pre+s+post))
from collections import defaultdict
D=defaultdict(lambda:[0,0,b''])
for (s,b),o in zip(cs,run([('ye',0,b) for _,b in cs])):
    e=o.startswith(b'ERR'); D[(s,b[:1])][e]+=1; D[(s,b[:1])][2]=o[:70] if e else D[(s,b[:1])][2]
def printable(s):
    try: u=s.decode()
    except: return False
    c=ord(u); return c in(9,10,13,0x85) or 0x20<=c<=0x7e or 0xa0<=c<=0xd7ff or 0xe000<=c<=0xfffd or c>=0x10000
for (s,q),(a,e,m) in sorted(D.items()):
    w=printable(s)
    if (w and e) or (not w and a): print('yaml',s,q,'acc',a,'rej',e,m)
# crash fuzz
cm=['ye','ym','yc','yd','ys','qr','cv','cd','cD','cV','cs','ck','cj','cp','mv','md','mf','ms','xs','xd','pr','pk','jv','jd','jc','jp','jf','jy','jn','qt','qn','qc']
al=[b'\x00',b'[',b'{',b'"',b':',b' ',b'\n',b'\xff',b'-',b'&a',b'*a',b'<',b'>',b'!',b'\x9f',b'\xbf',b'\x7f',b'%',b'1',b'\xc1',b'|',b'?']
X=[b''.join(random.choice(al) if random.random()<.6 else random.randbytes(1) for _ in range(random.randint(0,24))) for _ in range(6000)]
for m in cm:
    r=run([(m,8 if m=='ck' else 300 if m=='cs' else 3,x) for x in X])
    if None in r: print('crash',m)
print('crash fuzz',len(cm)*len(X))
