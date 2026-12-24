import random,sys,struct,msgpack
from h import *
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
class Bad(Exception): pass
def ei(v):
    if v>=0:
        if v<128: return bytes([v])
        for t,l in((0xcc,1),(0xcd,2),(0xce,4),(0xcf,8)):
            if v<256**l: return bytes([t])+v.to_bytes(l,'big')
    if v>=-32: return struct.pack('b',v)
    for t,l in((0xd0,1),(0xd1,2),(0xd2,4),(0xd3,8)):
        if v>=-(256**l)//2: return bytes([t])+v.to_bytes(l,'big',signed=True)
def lenh(k,n):
    if k=='s': return bytes([0xa0|n]) if n<32 else b'\xd9'+bytes([n]) if n<256 else b'\xda'+struct.pack('>H',n) if n<65536 else b'\xdb'+struct.pack('>I',n)
    if k=='b': return b'\xc4'+bytes([n]) if n<256 else b'\xc5'+struct.pack('>H',n) if n<65536 else b'\xc6'+struct.pack('>I',n)
    if k=='a': return bytes([0x90|n]) if n<16 else b'\xdc'+struct.pack('>H',n)
    if k=='m': return bytes([0x80|n]) if n<16 else b'\xde'+struct.pack('>H',n)
    return {1:b'\xd4',2:b'\xd5',4:b'\xd6',8:b'\xd7',16:b'\xd8'}.get(n) or (b'\xc7'+bytes([n]) if n<256 else b'\xc8'+struct.pack('>H',n) if n<65536 else b'\xc9'+struct.pack('>I',n))
def ts(p):
    if len(p)==4: s,n=struct.unpack('>I',p)[0],0
    elif len(p)==8: x=struct.unpack('>Q',p)[0]; n=x>>34; s=x&((1<<34)-1)
    elif len(p)==12: n,s=struct.unpack('>Iq',p)
    else: raise Bad
    if n>999999999: raise Bad
    if 0<=s<1<<32 and n==0: return b'\xd6\xff'+struct.pack('>I',s)
    if 0<=s<1<<34: return b'\xd7\xff'+struct.pack('>Q',n<<34|s)
    return b'\xc7\x0c\xff'+struct.pack('>Iq',n,s)
def dec(b,p,d=0):
    if d>120: raise RecursionError
    if p>=len(b): raise Bad
    c=b[p]; p+=1
    def take(n):
        nonlocal p
        if p+n>len(b): raise Bad
        r=b[p:p+n]; p+=n; return r
    be=lambda n:int.from_bytes(take(n),'big')
    def st(n):
        v=take(n)
        try: v.decode()
        except UnicodeDecodeError: raise Bad
        return p,lenh('s',n)+v
    def cont(n,m):
        nonlocal p
        if n*(m+1)>len(b)-p: raise Bad
        o=lenh('m' if m else 'a',n)
        if n*(m+1)>len(b)-p: raise Bad
        for _ in range(n*(m+1)): p,x=dec(b,p,d+1); o+=x
        return p,o
    def ext(n):
        k=take(1); v=take(n)
        if k==b'\xff': return p,ts(v)
        return p,lenh('e',n)+k+v
    if c<0x80 or c>=0xe0: return p,bytes([c])
    if c<0x90: return cont(c&15,1)
    if c<0xa0: return cont(c&15,0)
    if c<0xc0: return st(c&31)
    if c in(0xc0,0xc2,0xc3): return p,bytes([c])
    if c==0xc1: raise Bad
    if c<=0xc6: n=be(1<<(c-0xc4)); v=take(n); return p,lenh('b',n)+v
    if c<=0xc9: return ext(be(1<<(c-0xc7)))
    if c<=0xcb: v=take(4 if c==0xca else 8); return p,bytes([c])+v
    if c<=0xcf: v=be(1<<(c-0xcc)); return p,ei(v)
    if c<=0xd3: l=1<<(c-0xd0); v=int.from_bytes(take(l),'big',signed=True); return p,ei(v)
    if c<=0xd8: return ext(1<<(c-0xd4))
    if c<=0xdb: return st(be(1<<(c-0xd9)))
    if c<=0xdd: return cont(be(2 if c==0xdc else 4),0)
    return cont(be(2 if c==0xde else 4),1)
def g(d):
    r=random.random()
    if d<=0 or r<.6:
        k=random.randrange(8)
        if k==0: return random.choice([bytes([random.randrange(128)]),bytes([random.randrange(224,256)]),b'\xc0',b'\xc2',b'\xc3'])
        if k==1: l=random.choice([0,1,2,3]); return bytes([random.choice([0xcc,0xd0])+l])+(random.randbytes(1<<l) if random.random()<.5 else random.choice([0,1,127,128,255,256,32767,32768,65535,65536,2**31-1,2**31,2**32-1,2**32,2**63-1,2**63,2**64-1,2**64-32,2**64-33,2**64-128,2**64-129]).to_bytes(8,'big')[-(1<<l):])
        if k==2: return b'\xca'+random.randbytes(4)
        if k==3: return b'\xcb'+random.randbytes(8)
        if k==4 or k==5:
            v=random.choice(['','a','é','😀','x'*31,'x'*32,'y'*255,'y'*256,'é'*random.randint(0,40)]).encode()
            if random.random()<.05: v+=bytes([random.randrange(256)])
            l=random.choice([0,1,2]); 
            if len(v)>=256 and l==0: l=1
            if k==4: return (bytes([0xa0|len(v)]) if len(v)<32 and random.random()<.5 else bytes([0xd9+l])+len(v).to_bytes(1<<l,'big'))+v
            return bytes([0xc4+l])+len(v).to_bytes(1<<l,'big')+v
        n=random.choice([1,2,4,8,16,12,0,5]); t=random.choice([-1,-1,-1,0,1,127,-128,-2]); v=random.randbytes(n)
        if t==-1 and random.random()<.8:
            nn=random.choice([0,1,999999999,10**9,random.randrange(10**9)]); s=random.choice([0,1,2**32-1,2**32,2**34-1,2**34,-1,-2**63,2**63-1,random.getrandbits(40)])
            v=random.choice([struct.pack('>I',s&0xffffffff),struct.pack('>Q',(nn<<34|(s&(2**34-1)))&(2**64-1)),struct.pack('>Iq',nn,s)]); n=len(v)
        if n in(1,2,4,8,16) and random.random()<.7: return bytes([0xd4+n.bit_length()-1])+struct.pack('b',t)+v
        l=random.choice([0,1,2]); return bytes([0xc7+l])+n.to_bytes(1<<l,'big')+struct.pack('b',t)+v
    m=r>.8; n=random.randint(0,5) if random.random()<.9 else random.randint(14,18)
    if n>8: d=0
    h=random.choice([bytes([(0x80 if m else 0x90)|n])] if n<16 else []+[bytes([0xde if m else 0xdc])+struct.pack('>H',n),bytes([0xdf if m else 0xdd])+struct.pack('>I',n)])
    return h+b''.join(g(d-1) for _ in range(n*(1+m)))
def mut(b):
    b=bytearray(b)
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(b)); k=random.random()
        if k<.3: b[i:i]=bytes([random.randrange(256)])
        elif k<.55: del b[i:i+random.randint(1,3)]
        elif b: b[i%len(b)]=random.randrange(256)
    return bytes(b)
cs=[]
for _ in range(N):
    x=g(random.randint(0,4)); r=random.random(); cs.append(x if r<.6 else mut(x) if r<.85 else x+g(2) if r<.95 else random.randbytes(random.randint(0,9)))
def ref(b):
    try: p,e=dec(b,0); return e if p==len(b) else None
    except Bad: return None
R=[ref(b) for b in cs]; print(N,'ok',sum(r is not None for r in R))
for m in('mv','md','ms','mk'):
    out=run([(m,0,b) for b in cs]); bad=0
    for b,r,o in zip(cs,R,out):
        if m in('ms','mk'): r=b'ok' if r is not None else None
        ok= o.startswith(b'ERR') if r is None else o==r
        if not ok: bad+=1; bad<6 and print(m,b.hex()[:200],r and r.hex()[:200],o[:60],o.hex()[:200])
    print(m,'bad',bad)
for n in(1,2,5,100000):
    out=run([('mf',n,b) for b in cs]); bad=0
    for b,o in zip(cs,out):
        w=[];p=0;e='Eof'
        while p<len(b):
            try: q,_=dec(b,p); w.append(b[p:q]); p=q
            except Bad: e='ERR'; break
        L=o.decode().split('\n'); vs=[bytes.fromhex(x[2:]) for x in L[:-1]]
        ok=vs==w and (('ERR' in L[-1] or 'Invalid' in L[-1])==(e=='ERR'))
        if not ok: bad+=1; bad<6 and print('mf',n,b.hex()[:200],e,[x.hex() for x in w][:4],o[-200:])
    print('mf',n,'bad',bad)
