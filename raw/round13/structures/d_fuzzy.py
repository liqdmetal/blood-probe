import random,sys,collections,itertools
from cm import *
seed=int(sys.argv[1]);N=int(sys.argv[2]);R=random.Random(seed);st=collections.Counter()
import unicodedata
def units(b):
    out=[];i=0
    while i<len(b):
        for n in (1,2,3,4):
            try:
                c=b[i:i+n].decode('utf8')
                if len(c)==1: out.append((c,i,n));break
            except UnicodeDecodeError: pass
        else: out.append((b[i],i,1));n=1
        i+=n
    return out
def fold(c):
    if isinstance(c,int): return c
    if c=='ẞ': return 'ß'
    f=c.casefold();return f if len(f)==1 else c
def up(c): return isinstance(c,str) and c.isupper()
def lo(c): return isinstance(c,str) and c.islower()
def smart(mode,nd):
    if mode=='i': return True
    if mode=='c': return False
    return not any(up(c) for c,_,_ in units(nd))
def bon(U,k):
    if k==0: return 16
    p,c=U[k-1][0],U[k][0]
    if p in('/','\\'): return 10
    if isinstance(p,str) and p in '_-.: \t': return 8
    if lo(p) and up(c): return 9
    return 0
def eq(a,b,f): return fold(a)==fold(b) if f else a==b
def best(nd,hy,f):
    A,H=units(nd),units(hy)
    if not A: return 0
    B=[bon(H,k) for k in range(len(H))]
    prev=None
    for i,(c,_,w) in enumerate(A):
        cur=[None]*len(H);g=None  # g: best prev score with gap, stored + end offset
        for k,(h,s,l) in enumerate(H):
            if i and k>=2 and prev[k-2] is not None:
                q=prev[k-2]+H[k-2][1]+H[k-2][2]
                if g is None or q>g: g=q
            if not eq(c,h,f): continue
            base=16*w+12*(w-1)-(1 if f and c!=h else 0)
            if i==0: cur[k]=base+B[k];continue
            o=[]
            if k and prev[k-1] is not None: o.append(prev[k-1]+12)
            if g is not None: o.append(g-s-2+B[k])   # -(3+(gap-1))
            if o: cur[k]=base+max(o)
        prev=cur
    x=[v for v in prev if v is not None]
    return max(x) if x else None
def score_at(nd,hy,f,ps):
    A,H=units(nd),units(hy);byb={s:k for k,(c,s,l) in enumerate(H)}
    i=0;sc=0;end=None
    for c,_,w in A:
        if i>=len(ps) or ps[i] not in byb: return 'badpos'
        k=byb[ps[i]];h,s,l=H[k]
        if ps[i:i+l]!=list(range(s,s+l)) or not eq(c,h,f): return 'badpos2'
        sc+=16*w+12*(w-1)-(1 if f and c!=h else 0)
        if end is None: sc+=bon(H,k)
        elif s==end: sc+=12
        elif s<end: return 'order'
        else: sc+=bon(H,k)-2-(s-end)
        end=s+l;i+=l
    return sc if i==len(ps) else 'extra'
def al(c): return isinstance(c,str) and unicodedata.category(c)[0] in 'LN'
def anch(nd,hy,f,k):
    A,H=units(nd),units(hy)
    if not A: return None
    n=len(A);m=len(H)
    rng=range(m-n+1) if k<2 else ([0] if k==2 or k==4 else [m-n])
    if m<n or (k==4 and m!=n): return None
    for a in rng:
        if all(eq(A[j][0],H[a+j][0],f) for j in range(n)):
            if k==1 and ((a and al(H[a-1][0])) or (a+n<m and al(H[a+n][0]))): continue
            mis=sum(A[j][0]!=H[a+j][0] for j in range(n)) if f else 0
            L=len(nd);return 32+16*L+12*(L-1)+bon(H,a)-mis,H[a][1],H[a+n-1][1]+H[a+n-1][2]
    return None
def parse(q,x):
    toks=[];i=0;n=len(q);sp=' \t\n\f\r\v'
    while 1:
        while i<n and q[i] in sp: i+=1
        if i>=n: break
        t='';
        while i<n and q[i] not in sp or (i<n and False):
            if q[i]=='\\' and i+1<n and q[i+1]==' ': t+=' ';i+=2
            else: t+=q[i];i+=1
        toks.append(t)
    out=[]
    for r in toks:
        neg=r[0]=='!'
        if neg: r=r[1:]
        tail=len(r.encode())>1 and r[-1]=='$'
        if tail: r=r[:-1]
        head=r[:1]=='^';qu=r[:1]=="'"
        bd=qu and len(r.encode())>2 and r[-1]=="'"
        if head or qu: r=r[1:]
        if bd: r=r[:-1]
        if not r: continue
        k=1 if bd else ((5 if neg or x else 0) if qu else 4 if head and tail else 2 if head else 3 if tail else 0 if neg or x else 5)
        out.append((neg,k,r))
    return out
ASC=['ab','abAB/_','abcAC/_-. :\\x','sSkKaA/']
UNI=['aéÉb_/','sSſkKK/a','дД/aA_','ßẞaſs','abé😀/A','aA٣_1b中']
def word(al,n): return ''.join(R.choice(al) for _ in range(n))
def gen():
    al_=R.choice(ASC if R.random()<.6 else UNI)
    hl=R.choice([0,1,3,8,12,15,16,17,24,31,32,33,48,63,64,65,100,127,128,129,200])
    if R.random()<.01: hl=R.choice([1000,4095,4096,4097,5000])
    h=word(al_,hl)
    if R.random()<.3: h+=word('zyq.',R.randrange(80));h=word('zyqZ /',R.randrange(60))+h
    r=R.random()
    if r<.6 and h:
        n=R.choice([1,1,2,2,3,4,5,8,12,17,R.randrange(1,40)]);ix=sorted(R.sample(range(len(h)),min(n,len(h))));nd=''.join(h[i] for i in ix)
    elif r<.75 and h: i=R.randrange(len(h));nd=h[i:i+R.randrange(1,12)]
    elif r<.76: nd=word(al_,R.randrange(200,300));h=nd[:128]+'zz'+nd[128:]
    else: nd=word(al_,R.randrange(0,6))
    if R.random()<.5: nd=''.join(c.swapcase() if len(c.swapcase())==1 and R.random()<.4 else c for c in nd)
    if R.random()<.3: nd=nd.lower()
    a,b=nd.encode(),h.encode()
    if R.random()<.06 and b:
        b=bytearray(b);b[R.randrange(len(b))]=R.choice([0x80,0xc5,0xe2,0xff]);b=bytes(b)
        if R.random()<.4 and a: a=bytearray(a);a[R.randrange(len(a))]=0xc5;a=bytes(a)
    return a,b
L=[];E=[]
hx=lambda b:'-'+b.hex() if len(b)==0 else b.hex()
while len(L)<N:
    r=R.random()
    if r<.75:
        nd,hy=gen();mode=R.choice('sci');f=smart(mode,nd)
        A,H=units(nd),units(hy)
        big=len(A)>250 or len(nd)>256 or len(hy)>4000
        b=best(nd,hy,f) if len(nd) else 0
        if len(nd)==0: st['empty']+=1
        an=[anch(nd,hy,f,k) for k in range(5)]
        aexp=''.join('-:,' if q is None else f'{q[0]}:{q[1]}:{q[2]},' for q in an)
        def ck(o,nd=nd,hy=hy,f=f,b=b,big=big,aexp=aexp):
            s,m,q,an=o.split(' ')
            if q!=str(int(b is not None)): return f'subseq {b}'
            if an!=aexp: return 'anch '+aexp
            if b is None: return True if s==m=='-' else 'want none'
            if s=='-' or m=='-': return f'want {b}'
            ms,mp=m.split(':');ps=[int(x) for x in mp.split(',')[:-1]]
            if s!=ms: return f'score_only {s} != match {ms} best {b}'
            if nd and str(score_at(nd,hy,f,ps))!=ms: return f'positions score {score_at(nd,hy,f,ps)} best {b}'
            if big:
                st['big']+=1;return int(s)<=b or 'above best'
            return True if int(s)==b else f'best {b}'
        L.append(f'f {mode} {hx(nd)} {hx(hy)}');E.append(ck);st['hit' if b is not None else 'miss']+=1
    else:
        al_=R.choice(ASC[:3] if R.random()<.7 else UNI)
        def term():
            t=word(al_.replace('\\',''),R.randrange(0,4))
            if R.random()<.1: t+='\\ '+word(al_,1)
            return R.choice(['','','','!',"'","!'",'^','!^'])+t+R.choice(['','','','$',"'","'$"])
        q=' '.join(term() for _ in range(R.randrange(0,4)))
        if R.random()<.1: q=word(" \\!'^$ab\té|",R.randrange(12))
        x=R.choice('fx');T=parse(q,x=='x')
        if R.random()<.35:
            L.append(f'p {x} {hx(q.encode())}');E.append(''.join(f'{int(n)}{k}{t.encode().hex()},' for n,k,t in T));st['parse']+=1;continue
        mode=R.choice('sci');lim=R.choice([0,0,1,2,3,10])
        ls=[word(al_,R.choice([0,1,2,4,8,20,40,70])) for _ in range(R.choice([1,3,8,30]))]
        res=[]
        for i,l in enumerate(ls):
            b=l.encode();tot=0
            for n,k,t in T:
                tb=t.encode();f=smart(mode,tb)
                s=best(tb,b,f) if k==5 else (lambda q:None if q is None else q[0])(anch(tb,b,f,k))
                if n: s=0 if s is None else None
                if s is None: break
                tot+=s
            else: res.append((-tot,len(b),i))
        res.sort()
        if lim: res=res[:lim]
        L.append(f'q {mode} {x} {hx(q.encode())} {lim} '+';'.join(l.encode().hex() for l in ls));E.append(''.join(f'{i}:{-s},' for s,_,i in res));st['rank']+=1
print('seed',seed,'ops',len(L),'bad',cmp('pr_misc',L,E,ctx=0,maxbad=6),dict(st))
