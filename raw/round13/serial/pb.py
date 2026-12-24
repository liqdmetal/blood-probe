import random,sys,struct
from h import *
random.seed(int(sys.argv[1])); N=int(sys.argv[2])
class Bad(Exception): pass
def vi(b,p,e):
    v=0
    for i in range(10):
        if p>=e: raise Bad
        c=b[p]; p+=1
        if i==9 and c>1: raise Bad
        v|=(c&127)<<(7*i)
        if c<128: return v,p
    raise Bad
def s(v,n): v&=(1<<n)-1; return v-(1<<n) if v>>(n-1) else v
zz=lambda v:(v>>1)^-(v&1)
def pk(b,f):
    p=0;o=[]
    try:
        while p<len(b): v,p=vi(b,p,len(b)); o.append(f(v))
    except Bad: return 'E'
    return '['+', '.join(map(str,o))+']'
def fx(b,n,sg):
    if len(b)%n: return 'E'
    return '['+', '.join(str(int.from_bytes(b[i:i+n],'little',signed=sg)) for i in range(0,len(b),n))+']'
B1=lambda x:str(bool(x)).lower()
def walk(b,p,e,g=None,d=0):
    o=''
    while True:
        if p>=e:
            if g is not None: raise Bad
            return o,p
        k,p=vi(b,p,e)
        if k>0xffffffff or k>>3==0 or k&7>5: raise Bad
        w=k&7;n=k>>3
        if w==4:
            if g!=n: raise Bad
            return o,p
        if w==0:
            v,p=vi(b,p,e); o+=f'{n} WireType.Varint {v} {v&0xffffffff} {s(v,64)} {s(v,32)} {zz(v&0xffffffff)} {zz(v)} {B1(v)} {s(v,32)}\n'
        elif w in(1,5):
            l=8 if w==1 else 4
            if p+l>e: raise Bad
            o+=f"{n} WireType.Fixed{l*8} {int.from_bytes(b[p:p+l],'little')} {int.from_bytes(b[p:p+l],'little',signed=True)}\n"; p+=l
        elif w==2:
            l,p=vi(b,p,e)
            if p+l>e: raise Bad
            x=b[p:p+l]; p+=l
            try: x.decode(); u=' s'
            except UnicodeDecodeError: u=' sE'
            o+=f"{n} WireType.LengthDelimited {x.hex()} pu{pk(x,int)} ps{pk(x,lambda v:zz(v&0xffffffff))} pi{pk(x,lambda v:s(v,32))} pf{fx(x,4,False)} pg{fx(x,8,True)} pb{pk(x,B1)}{u}\n"
        else:
            r,p=walk(b,p,e,n,d+1); o+=f'{n} WireType.StartGroup ({r})\n'
def ev(v):
    o=b''
    while True:
        if v<128: o+=bytes([v]); break
        o+=bytes([v&127|128]); v>>=7
    if random.random()<.05 and len(o)<9: o=o[:-1]+bytes([o[-1]|128])+b'\x80'*random.randint(0,9-len(o))+b'\x00'
    return o
def V(): return random.choice([0,1,127,128,2**31-1,2**31,2**32-1,2**32,2**63-1,2**63,2**64-1,random.getrandbits(random.randint(1,64))])
def g(d):
    o=b''
    for _ in range(random.randint(0,4)):
        n=random.choice([1,2,15,16,2047,2**29-1,random.randint(1,2**29-1)]); r=random.random()
        if r<.3: o+=ev(n<<3)+ev(V())
        elif r<.4: o+=ev(n<<3|1)+random.randbytes(8)
        elif r<.5: o+=ev(n<<3|5)+random.randbytes(4)
        elif r<.85 or d<=0:
            x=random.choice([lambda:g(d-1) if d>0 else b'',lambda:b''.join(ev(V()) for _ in range(random.randint(0,20))),lambda:random.randbytes(random.choice([0,1,4,8,16,40])),lambda:'héé😀'.encode()*random.randint(1,9),lambda:bytes(random.randrange(3) for _ in range(random.randint(0,40)))])(); o+=ev(n<<3|2)+ev(len(x))+x
        else: o+=ev(n<<3|3)+g(d-1)+ev((n if random.random()<.95 else 7)<<3|4)
    return o
def mut(b):
    b=bytearray(b)
    for _ in range(random.randint(1,3)):
        i=random.randint(0,len(b)); k=random.random()
        if k<.3: b[i:i]=bytes([random.randrange(256)])
        elif k<.55: del b[i:i+random.randint(1,3)]
        elif b: b[i%len(b)]=random.randrange(256)
    return bytes(b)
cs=[]
for _ in range(N): x=g(3); cs.append(x if random.random()<.65 else mut(x))
out=run([('pr',0,b) for b in cs]); bad=ok=0
for b,o in zip(cs,out):
    try: w=walk(b,0,len(b))[0]; ok+=1
    except Bad: w=None
    o=o.decode()
    if (w is None and 'ERR' not in o) or (w is not None and o!=w): bad+=1; bad<6 and print(b.hex()[:300],'\nW',w and w[:400],'\nG',o[:400])
print('proto',N,ok,'bad',bad)
