import random,sys,math
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed);L=[];E=[];M=2**64;m=2**32
def r64(): return R.choice([0,1,M-1,1<<R.randrange(64),(1<<R.randrange(1,65))-1,R.getrandbits(64),R.getrandbits(R.randrange(1,65)),M-1-(1<<R.randrange(64)),R.getrandbits(32)**2])
def cl(a,b):
    r=0
    for i in range(64):
        if b>>i&1:r^=a<<i
    return r%M
def rot(x,n,w): n%=w;return ((x<<n)|(x>>(w-n)))&((1<<w)-1)
sg=lambda x,w:x-(1<<w) if x>>(w-1) else x
def bits():
    a,b,c,n=r64(),r64(),r64(),R.choice([0,1,31,32,63,64,65,R.randrange(200)])
    tz=lambda x,w:w if x==0 else (x&-x).bit_length()-1
    px=0;p=0
    for i in range(64):
        p^=a>>i&1;px|=p<<i
    e=[bin(a).count('1'),64-a.bit_length(),tz(a,64),int(f'{a:064b}'[::-1],2),int.from_bytes(a.to_bytes(8,'big'),'little'),rot(a,n,64),rot(a,-n,64),math.isqrt(a),px,cl(a,b),a*b>>64,a&(a-1) if a else 0,min(a+b,M-1),max(a-b,0),min(a*b,M-1),a*b>>64,a*b%M]
    s=a+b+(c&1);d=a-b-(c&1);e+=[s%M,s>>64,d%M,int(d<0)]
    e+=['-','-'] if c==0 or b>=c else list(divmod(b*M+a,c))
    x,y=a%m,b%m;X,Y=sg(x,32),sg(y,32);cp=lambda v:max(-2**31,min(2**31-1,v))%m
    e+=[bin(x).count('1'),32-x.bit_length(),tz(x,32),int(f'{x:032b}'[::-1],2),int.from_bytes(x.to_bytes(4,'big'),'little'),rot(x,n%m,32),x*y>>32,min(x*y,m-1),cp(X*Y),cp(X-Y),math.isqrt(x)]
    L.append(f'B {a} {b} {c} {n}');E.append(' '.join(map(str,e))+' ')
def rb(): 
    k=R.randrange(5)
    return bytes(R.getrandbits(8) if k==0 else R.choice([0,127,128,255,1]) if k==1 else R.randrange(20) if k==2 else R.choice([64,65,90,91,97,122,48,193]) if k==3 else 255 for _ in range(64))
S=lambda x:x-256 if x>127 else x
def simd():
    A,B=rb(),rb()
    if R.random()<.2: B=bytes(a if R.random()<.5 else b for a,b in zip(A,B))
    k=R.randrange(65);acc=R.choice([0,m-1,2**31-1,2**31,R.getrandbits(32)]);e=[]
    for n in(16,32,64):
        a,b=A[:n],B[:n];z=lambda f:bytes(f(x,y)&255 for x,y in zip(a,b)).hex();bm=lambda f:sum(1<<i for i in range(n) if f(a[i],b[i]))
        kk=k%(n+1);c=[x for x,y in zip(a,b) if x>y]
        cs=lambda v:max(-128,min(127,v))
        e+=[z(lambda x,y:x+y),z(lambda x,y:x-y),z(lambda x,y:x*y),z(lambda x,y:x&y),z(lambda x,y:x^y),z(lambda x,y:min(255,x+y)),z(lambda x,y:max(0,x-y)),z(min),z(max),z(lambda x,y:bin(x).count('1')),
            bytes(a[(i&~15)+b[i]] if b[i]<16 else 0 for i in range(n)).hex(),(a+b)[kk:kk+n].hex(),(bytes(c)+bytes(n-len(c))).hex(),z(max),z(lambda x,y:x+32 if 65<=x<=90 else x),
            sum(a)%256,bm(lambda x,y:x==y),bm(lambda x,y:x<y),bm(lambda x,y:48<=x<=90),
            z(lambda x,y:cs(S(x)+S(y))),z(lambda x,y:cs(S(x)-S(y))),z(lambda x,y:min(S(x),S(y))),z(lambda x,y:max(S(x),S(y))),bm(lambda x,y:S(x)<S(y)),sum(a)%256,(A[n+3:2*n+3]+bytes([7])*n)[:n].hex() if n<64 else (A[50:]+bytes([7])*50).hex()]
    I=lambda x:x
    dot=lambda n,f,g:[(acc+sum(f(A[4*q+j])*g(B[4*q+j]) for j in range(4)))%m for q in range(n)]
    e+=dot(4,S,S)+dot(4,I,S)+dot(4,I,I)+dot(8,S,S)+dot(8,I,S)+dot(16,I,S)+[(A[2*q]*S(B[2*q])+A[2*q+1]*S(B[2*q+1]))%m for q in range(8)]
    L.append(f'S {A.hex()} {B.hex()} {k} {acc}');E.append(' '.join(map(str,e))+' ')
for _ in range(N): R.choice([bits,simd])()
def why(e):
    def f(o):
        if o==e: return True
        a,b=o.split(' '),e.split(' ');return [(i,x,y) for i,(x,y) in enumerate(zip(a,b)) if x!=y][:5],len(a),len(b)
    return f
print('seed',seed,'n',N,'bad',cmp('pr_simd',L,[why(e) for e in E],0,3))
