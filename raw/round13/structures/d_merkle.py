import random,sys,hashlib
from cm import *
try:
    import blake3 as b3; B3=lambda x:b3.blake3(x).digest()
except ImportError: B3=None
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed)
S=lambda x:hashlib.sha256(x).digest()
def mth(H,l):
    n=len(l)
    if n==0: return H(b'')
    if n==1: return l[0]
    k=1<<((n-1).bit_length()-1);return H(b'\1'+mth(H,l[:k])+mth(H,l[k:]))
def path(H,m,l):
    n=len(l)
    if n<=1: return []
    k=1<<((n-1).bit_length()-1)
    return path(H,m,l[:k])+[mth(H,l[k:])] if m<k else path(H,m-k,l[k:])+[mth(H,l[:k])]
def plen(m,n):
    c=0
    while n>1:
        k=1<<((n-1).bit_length()-1);c+=1
        if m<k: n=k
        else: m-=k;n-=k
    return c
def rootp(H,m,n,p,leaf):
    if n==1: return leaf
    k=1<<((n-1).bit_length()-1)
    return H(b'\1'+rootp(H,m,k,p[:-1],leaf)+p[-1]) if m<k else H(b'\1'+p[-1]+rootp(H,m-k,n-k,p[:-1],leaf))
L=[];E=[]
def enc(a,m,n,p): return bytes([1,a])+m.to_bytes(8,'big')+n.to_bytes(8,'big')+len(p).to_bytes(2,'big')+b''.join(p)
hx=lambda b:b.hex() or '-'
while len(L)<N:
    sha=B3 is None or R.random()<.7;H=S if sha else B3;t='s' if sha else 'b';al=1 if sha else 2
    n=R.choice([0,1,2,3,4,5,7,8,9,15,16,17,31,33,R.randrange(100)])
    lv=[R.randbytes(R.choice([0,1,31,32,33,54,55,56,63,64,65,100,119,1023,1024,1025,R.randrange(3000)]) if n<20 else R.randrange(80)) for _ in range(n)]
    hs=[H(b'\0'+x) for x in lv];rt=mth(H,hs);ps=[path(H,i,hs) for i in range(n)]
    L.append(f'm {t} '+','.join(hx(x) for x in lv));E.append(rt.hex()+'111 '+''.join(enc(al,i,n,p).hex()+',' for i,p in enumerate(ps)))
    for _ in range(12):
        if n and R.random()<.7: i=R.randrange(n);nn,leaf,p,r=n,lv[i],list(ps[i]),rt
        else:
            nn=R.choice([1,2**64-1,2**63,2**63+1,R.randrange(1,2**64),R.randrange(1,2**20)]);i=R.choice([0,nn-1,R.randrange(nn)]);leaf=R.randbytes(5)
            p=[R.randbytes(32) for _ in range(plen(i,nn))];r=rootp(H,i,nn,p,H(b'\0'+leaf))
        pi=i;pn=nn;hn=nn;pl=leaf;a2=al;t2=t;tr=b''
        q=R.random()
        if q<.4: pass
        elif q<.45: pi=R.choice([i+1,i^1,nn,max(0,i-1)])%2**64
        elif q<.5: pn=min(2**64-1,nn+1)
        elif q<.55: hn=min(2**64-1,nn+1)
        elif q<.6: pl=leaf+b'x'
        elif q<.65 and p: p.pop(R.randrange(len(p)))
        elif q<.7: p.insert(R.randrange(len(p)+1),R.randbytes(32))
        elif q<.75 and p: j=R.randrange(len(p));p[j]=bytes([p[j][0]^1])+p[j][1:]
        elif q<.8: a2=3-al
        elif q<.85: tr=b'\0'
        elif q<.9: r=bytes([r[0]])+r[1:31]+bytes([r[31]^1])
        w=bytearray(enc(a2,pi,pn,p)+tr)
        if q>.95: j=R.randrange(len(w));w[j]^=1<<R.randrange(8)
        elif q>.93: w=w[:R.randrange(len(w))]
        w=bytes(w);at=R.choice([i,i,i,0,i+1])%2**64
        # model decode
        res='ERR'
        if len(w)>=20 and w[0]==1 and w[1] in(1,2):
            m_=int.from_bytes(w[2:10],'big');n_=int.from_bytes(w[10:18],'big');c=int.from_bytes(w[18:20],'big')
            if n_ and m_<n_ and c==plen(m_,n_) and len(w)==20+32*c:
                pp=[w[20+32*z:52+32*z] for z in range(c)]
                ok=w[1]==al and n_==hn and rootp(H,m_,n_,pp,H(b'\0'+pl))==r
                res=f'{int(ok)}{int(ok and m_==at)}'*2
        L.append(f'v {t} {hn} {r.hex()} {at} {hx(pl)} {hx(w)}');E.append(res)
print('seed',seed,'blake3',B3 is not None,'ops',len(L),'bad',cmp('pr_misc',L,E,ctx=0))
