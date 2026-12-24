import sys; sys.argv=['x','7','6000']
import pb
from pb import *
random.random=random.random
# unknown
def ev1(v):
    o=b''
    while True:
        if v<128: return o+bytes([v])
        o+=bytes([v&127|128]); v>>=7
def split(b):
    p=0;o=[]
    while p<len(b):
        k,q=vi(b,p,len(b)); n,w=k>>3,k&7
        if k>0xffffffff or n==0 or w in(4,6,7): raise Bad
        if w==0: _,q=vi(b,q,len(b))
        elif w==1: q+=8
        elif w==5: q+=4
        elif w==2: l,q=vi(b,q,len(b)); q+=l
        else: _,q=walk(b,q,len(b),n)
        if q>len(b): raise Bad
        o.append((n,b[p:q])); p=q
    return o
bad=0; C=[(b,random.choice([1,2,15,16])) for b in cs]
out=[run([('pk',n,b) for b,_ in C]) for n in(1,2,15,16)]
for i,(b,n) in enumerate(C):
    o=out[(1,2,15,16).index(n)][i].decode()
    try: w=split(b)
    except Bad: w=None
    if w is None: ok=o.startswith('ERR')
    else:
        g=[x for k,x in w if k==n]
        ok=o==b.hex()+f' {len(g)}'+''.join(' '+x.hex() for x in g)+f' {len(g)} '+b''.join(x for k,x in w if k!=n).hex()
    if not ok: bad+=1; bad<5 and print('unk',n,b.hex()[:200],o[:200],w)
print('unk bad',bad)
S=lambda v,n:s(v,n); z=lambda v,n:((v<<1)^(v>>(n-1)))&((1<<n)-1)
M=(1<<64)-1
def enc(L):
    o=b''; le=lambda v,n:(v&((1<<8*n)-1)).to_bytes(n,'little')
    F=[lambda v:ev1(v&0xffffffff),ev1,lambda v:ev1(S(v,32)&M),ev1,lambda v:ev1(z(S(v,32),32)),lambda v:ev1(z(S(v,64),64)),lambda v:ev1(int(v!=0)),lambda v:ev1(S(v,32)&M),lambda v:le(v,4),lambda v:le(v,4),lambda v:le(v,4),lambda v:le(v,8),lambda v:le(v,8),lambda v:le(v,8)]
    W=[0]*8+[5,5,5,1,1,1]
    for v in L:
        for i in range(14):
            lo=i in(0,2,4,7,8,9,10)
            if (v&0xffffffff if lo else v)==0: continue
            o+=ev1((i+1)<<3|W[i])+F[i](v)
    if L:
        for i in range(14): x=b''.join(F[i](v) for v in L); o+=ev1((i+21)<<3|2)+ev1(len(x))+x
    return o
A=[[V() for _ in range(random.randint(0,40))] for _ in range(1500)]; bad=0
for L,o in zip(A,run([('pw',0,b''.join(struct.pack('<Q',v) for v in L)) for L in A])):
    if o!=enc(L): bad+=1; bad<4 and print(L[:5],o.hex()[:300],enc(L).hex()[:300])
print('write',len(A),bad)
