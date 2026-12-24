import sys,random,struct,re,json,io,contextlib
sys.argv=['x','5','1']
with contextlib.redirect_stdout(io.StringIO()): import cb,mp
import yfuzzgen as G
from ysem import *
from h import *
random.seed(9)
# msgpack ints
L=[]
W=[0,1,31,32,33,127,128,129,255,256,32767,32768,32769,65535,65536,2**31-1,2**31,2**31+1,2**32-1,2**32,2**63-1,2**63,2**64-1]
for v in [w for w in W]+[-w for w in W]+[random.getrandbits(64)>>random.randrange(64) for _ in range(500)]:
    for t,l,sg in((0xcc,1,0),(0xcd,2,0),(0xce,4,0),(0xcf,8,0),(0xd0,1,1),(0xd1,2,1),(0xd2,4,1),(0xd3,8,1)):
        try: L.append((v,bytes([t])+v.to_bytes(l,'big',signed=bool(sg))))
        except OverflowError: pass
    if 0<=v<128: L.append((v,bytes([v])))
    if -32<=v<0: L.append((v,struct.pack('b',v)))
bad=0
for (v,b),o in zip(L,run([('qm',0,b) for _,b in L])):
    f=lambda n,s:str(v) if (-(1<<n-1)<=v<(1<<n-1) if s else 0<=v<1<<n) else 'E'
    w='|'.join([f(8,0),f(16,0),f(32,0),f(64,0),f(8,1),f(16,1),f(32,1),f(64,1),f(64,0),f(64,1),f(64,0),f(64,1)])+'|'
    if o.decode()!=w: bad+=1; bad<5 and print('qm',v,b.hex(),o,w)
print('qm',len(L),bad)
L=[cb.g(0) for _ in range(6000)]; bad=0
for b,o in zip(L,run([('qc',0,b) for b in L])):
    r,fl=cb.ref(b)
    if r is None or r[0]!=len(b): continue
    e=r[1]; m=e[0]>>5; a=e[0]&31; n=a if a<24 else int.from_bytes(e[1:1+(1<<(a-24))],'big') if a<28 else 0
    u=str(n) if m==0 else 'E'; g=str(n) if m==1 else 'E'; i=str(n) if m==0 and n<2**63 else str(-1-n) if m==1 and n<2**63 else 'E'
    x=r[2]; fb='E'
    if x[0] in(0xf9,0xfa,0xfb):
        fv=struct.unpack('>'+{0xf9:'e',0xfa:'f',0xfb:'d'}[x[0]],x[1:])[0]; fb=str(struct.unpack('<Q',struct.pack('<d',fv))[0])
    pl=e[1 if a<24 else 1+(1<<(a-24)):] if m in(2,3) else b''
    B_=pl.hex() if m==2 else 'E'; T_=pl.hex() if m==3 else 'E'
    w=f'{u}|{g}|{i}|{fb}|{B_}|{T_}|'*2
    if o.decode()!=w and not(fv!=fv if x[0]>=0xf9 else False): bad+=1; bad<6 and print('qc',b.hex()[:100],o[:200],w[:200])
print('qc',len(L),bad)
# keyed
K=['a','b','','é','ab','a"b','\n','abcdefgh','abcdefghi','abcdefghijklmnopq','x'*33,'\ufffd','😀','\\','a/b','\x00']
def kq(k):
    o='"'
    for c in k:
        r=random.random()
        if c=='\ufffd' and r<.5: o+=random.choice(['\\ud800','\\udc00'])
        elif r<.2: o+=''.join('\\u%04x'%int.from_bytes(c.encode('utf-16-be')[i:i+2],'big') for i in range(0,len(c.encode('utf-16-be')),2))
        elif c=='/' and r<.6: o+='\\/'
        elif c in'"\\': o+='\\'+c
        elif c=='\n': o+='\\n'
        elif c=='\0': o+='\\u0000'
        else: o+=c
    return o+'"'
C=[]
ws=lambda:random.choice(['']*4+[' ','\n\t ','  '*9])
for _ in range(12000):
    n=random.randint(0,6) if random.random()<.8 else random.randint(7,40); it=[(random.choice(K),random.choice(['1','"x"','[1,{"a":2}]','{"a":{"b":3}}','null'])) for _ in range(n)]
    C.append((random.choice(K),it,'{'+','.join(ws()+kq(k)+ws()+':'+ws()+v+ws() for k,v in it)+'}'))
bad=0
for (k,it,s),o in zip(C,run([('qj',0,struct.pack('<I',len(k.encode()))+k.encode()+s.encode()) for k,_,s in C])):
    h=[v for q,v in it if q==k]; f=h[0] if h else None; l=h[-1] if h else 'N'
    w=f'{f or "E"}|{f or "N"}|{l}|{l}|{f or "N"}|'+''.join(('111' if q==k else '000')+';' for q,_ in it)
    if o.decode()!=w: bad+=1; bad<6 and print('qj',repr(k),s[:300],'\n ',o.decode()[:200],'\n ',w[:200])
print('qj',len(C),bad)
# next_doc
bad=0;C=[]
A=['1','-0','1.5e3','"a"','""','true','null','false','[]','{}','[1]','{"a":1}',' ','\n',' ','x','nul','01','1 2','"','[',',','1]','"a""b"','truefalse','1"a"','1[','null{}','-']
dec=json.JSONDecoder(parse_constant=lambda x:1/0)
C=[''.join(random.choice(A) for _ in range(random.randint(0,6))) for _ in range(12000)]
amb=0
for s,o in zip(C,run([('qn',0,s.encode()) for s in C])):
    a,b=o.decode().split('\n')if o.count(b'\n')==1 else o.decode().rsplit('\n',1)
    p=0;w=''
    while True:
        while p<len(s) and s[p] in ' \n': p+=1
        if p>=len(s): break
        try: v,q=dec.raw_decode(s,p)
        except Exception: w+='E'; break
        w+=s[p:q]+'|'; p=q
    if a!=b: bad+=1; bad<9 and print('qn cur/pull',repr(s),repr(a),repr(b),repr(w))
    elif a!=w: amb+=1; amb<9 and print('qn ref',repr(s),repr(a),repr(w))
print('qn',len(C),bad,amb)
# escapes
S=[''.join(random.choice(['a','"','\\','\n','\r','\t','\b','\f','\0','\x1f','\x7f','/','é','\u2028','😀','\ufffd','\x80','a'*15,'b'*33]) for _ in range(random.randint(0,20))) for _ in range(5000)]; bad=0
for n in(0,1):
    for s,o in zip(S,run([('js',n,s.encode()) for s in S])):
        t=o.decode()
        if json.loads(t)!=s or (n and not t.isascii()): bad+=1; bad<4 and print('js',repr(s),t)
print('js',len(S)*2,bad)
# yaml indent
Y=[G.gen() for _ in range(3000)]; e=[sem(x.decode()) for x in run([('ye',0,c.encode()) for c in Y])]
for n in(0,10,11,20,30,31,40,80,90,100,160,2550):
    t=run([('qy',n,c.encode()) for c in Y]); r=run([('ye',0,x) for x in t]); bad=0
    for c,a,x,y in sorted(zip(Y,e,t,r),key=lambda z:len(z[0])):
        if a is None: continue
        if sem(y.decode())!=a: bad+=1; bad<4 and print('qy',n,repr(c[:150]),x[:200],y[:150])
    print('qy',n,len(Y),bad)
