import sys,random,io,struct,collections,hashlib
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np, soundfile as sf
R=random.Random(int(sys.argv[1]));N=int(sys.argv[2])
def crc(b,poly,n):
    c=0
    for x in b:
        c^=x<<(n-8)
        for _ in range(8): c=((c<<1)^poly if c>>(n-1)&1 else c<<1)&((1<<n)-1)
    return c
class B:
    def __init__(s):s.v=[]
    def p(s,v,n):
        if n:s.v.append(format(v&((1<<n)-1),'0%db'%n))
    def u(s,n):s.v.append('0'*n+'1')
    def by(s):
        t=''.join(s.v);t+='0'*(-len(t)%8);return int('1'+t,2).to_bytes(len(t)//8+1,'big')[1:]
def utf(n):
    if n<128:return bytes([n])
    o=[]
    k=0
    while 1:
        o.insert(0,0x80|n&63);n>>=6;k+=1
        if n<(1<<(6-k)):return bytes([((0xff00>>(k+1))&255)|n]+o)
def residual(b,res,order,bs):
    po=R.randint(0,8)
    while po and (bs%(1<<po) or (bs>>po)<=order): po-=1
    m=1 if max([abs(x) for x in res],default=0)>1<<20 else R.randint(0,1);b.p(m,2);b.p(po,4);pb=[4,5][m];i=0
    for q in range(1<<po):
        n=(bs>>po)-(order if q==0 else 0);r=res[i:i+n];i+=n
        mx=max([abs(x) for x in r],default=0)
        if R.random()<.15 and mx<2**30:
            nb=max([ (x if x>=0 else ~x).bit_length()+1 for x in r],default=0)
            if not any(r):nb=R.choice([0,1])
            b.p((1<<pb)-1,pb);b.p(nb,5)
            for x in r:b.p(x,nb)
        else:
            av=sum(abs(x) for x in r)/max(1,n);k=min(max(0,int(av*1.4).bit_length()-R.randint(0,1)),(1<<pb)-2);k=min(max(k,(2*mx).bit_length()-7),(1<<pb)-2)
            b.p(k,pb)
            for x in r:
                z=x*2 if x>=0 else -2*x-1;b.u(z>>k);b.p(z,k)
FX=[[],[1],[2,-1],[3,-3,1],[4,-6,4,-1]]
def subf(b,s,bps):
    bs=len(s);w=0
    if any(s):
        while all(x>>w&1==0 for x in s):w+=1
    if w and R.random()<.3:w=R.randint(0,w)
    if w>=bps:w=bps-1
    t=[x>>w for x in s];bp=bps-w
    ch=[]
    if len(set(t))==1 and R.random()<.8:ch=['c']
    else:ch=['v']+['f']*2+['l']*3
    k=R.choice(ch)
    def hd(ty):
        b.p(0,1);b.p(ty,6)
        if w:b.p(1,1);b.u(w-1)
        else:b.p(0,1)
    if k=='f':
        o=R.randint(0,min(4,bs-1));c=FX[o];res=[t[i]-sum(c[j]*t[i-1-j] for j in range(o)) for i in range(o,bs)]
        if all(abs(x)<2**31-1 for x in res):
            hd(8+o)
            for x in t[:o]:b.p(x,bp)
            residual(b,res,o,bs);return
        k='v'
    if k=='l':
        o=R.randint(1,min(32,bs-1)) if bs>1 else 0
        for _ in range(4):
            if not o:break
            pr=R.randint(2,15);sh=R.randint(0,15);lim=1<<(pr-1)
            c=[max(-lim,min(lim-1,int(R.gauss(0,1)*(1<<sh)/o))) for _ in range(o)]
            if R.random()<.5 and (1<<sh)<lim:c=[1<<sh]+[0]*(o-1)
            res=[t[i]-(sum(c[j]*t[i-1-j] for j in range(o))>>sh) for i in range(o,bs)]
            if all(abs(x)<2**31-1 for x in res):
                hd(31+o)
                for x in t[:o]:b.p(x,bp)
                b.p(pr-1,4);b.p(sh,5)
                for x in c:b.p(x,pr)
                residual(b,res,o,bs);return
        k='v'
    if k=='c':hd(0);b.p(t[0],bp)
    else:
        hd(1)
        for x in t:b.p(x,bp)
def flac():
    bps=R.choice([4,5,8,12,16,16,20,24,24,32,R.randint(4,32)]);nc=R.choice([1,2,2,2,3,6,8]);var=R.random()<.5
    sr=R.choice([8000,44100,48000,96000,R.randint(1,655350),R.randint(1,1048575)])
    base=R.choice([16,17,192,576,256,R.randint(16,400)]);nf=R.randint(1,4)
    lo,hi=-(1<<bps-1),(1<<bps-1)-1
    bl=[(R.choice([16,192,256,R.randint(16,600)]) if var else base) for _ in range(nf)]
    if R.random()<.6:bl[-1]=R.randint(1,bl[-1])
    fr=[];pos=0;pcm=[[] for _ in range(nc)];sizes=[]
    for fi,bs in enumerate(bl):
        mode=R.randrange(5);chs=[]
        for c in range(nc):
            if mode==0:s=[R.randint(lo,hi) for _ in range(bs)]
            elif mode==1:s=[R.choice([lo,hi,0]) for _ in range(bs)]
            elif mode==2:
                a=R.uniform(0,hi);f=R.uniform(.01,1);s=[max(lo,min(hi,int(a*np.sin(f*i)+R.gauss(0,1)))) for i in range(bs)]
            elif mode==3:s=[R.randint(lo,hi)]*bs
            else:
                z=R.randint(1,bps-1);s=[(R.randint(lo,hi)>>z)<<z for _ in range(bs)]
            if c and R.random()<.4:s=[max(lo,min(hi,x+R.randint(-2,2))) for x in chs[0]]
            chs.append(s)
        ca=nc-1;enc=[(s,bps) for s in chs]
        if nc==2:
            q=R.choice([1,1,8,9,10]);ca=q;L,Rr=chs
            if q==8:enc=[(L,bps),([a-b for a,b in zip(L,Rr)],bps+1)]
            if q==9:enc=[([a-b for a,b in zip(L,Rr)],bps+1),(Rr,bps)]
            if q==10:enc=[([(a+b)>>1 for a,b in zip(L,Rr)],bps),([a-b for a,b in zip(L,Rr)],bps+1)]
        bc=6 if bs<=256 and R.random()<.5 else 7
        if bs==192:bc=R.choice([1,7])
        if bs==576:bc=R.choice([2,7])
        if bs==256:bc=R.choice([8,7,6])
        srs={8000:4,44100:9,48000:10,96000:11};so=[0]
        if sr in srs:so.append(srs[sr])
        if sr%1000==0 and sr//1000<256:so.append(12)
        if sr<65536:so.append(13)
        if sr%10==0 and sr//10<65536:so.append(14)
        sc=R.choice(so)
        zc=R.choice([0,{8:1,12:2,16:4,20:5,24:6,32:7}.get(bps,0)])
        h=B();h.p(0x3ffe,14);h.p(0,1);h.p(var,1);h.p(bc,4);h.p(sc,4);h.p(ca,4);h.p(zc,3);h.p(0,1)
        H=h.by()+utf(pos if var else fi)
        if bc==6:H+=bytes([bs-1])
        if bc==7:H+=struct.pack('>H',bs-1)
        if sc==12:H+=bytes([sr//1000])
        if sc==13:H+=struct.pack('>H',sr)
        if sc==14:H+=struct.pack('>H',sr//10)
        H+=bytes([crc(H,7,8)])
        b=B()
        for s,bp in enc:subf(b,s,bp)
        F=H+b.by();F+=struct.pack('>H',crc(F,0x8005,16));fr.append(F);pos+=bs
        for c in range(nc):pcm[c]+=chs[c]
    by=(bps+7)//8
    raw=b''.join(int(x).to_bytes(by,'little',signed=True) for t in zip(*pcm) for x in t)
    mn=min(bl[:-1] or bl) if var else base;mx=max(bl) if var else base
    if mn<16:mn=mx=max(16,mx)
    tot=R.choice([pos,pos,0]);md=R.choice([hashlib.md5(raw).digest(),bytes(16)])
    fs=R.random()<.5
    si=struct.pack('>HH',mn,mx)+(min(map(len,fr)).to_bytes(3,'big')+max(map(len,fr)).to_bytes(3,'big') if fs else bytes(6))
    si+=((sr<<44)|((nc-1)<<41)|((bps-1)<<36)|tot).to_bytes(8,'big')+md
    m=[(0,si)]
    if R.random()<.3:m.append((1,bytes(R.randrange(40))))
    if R.random()<.3:m.append((4,struct.pack('<I',3)+b'abc'+struct.pack('<I',1)+struct.pack('<I',5)+b'T=abc'))
    if R.random()<.2:m.append((2,b'abcd'+b'xx'))
    o=b'fLaC'
    for i,(t,d) in enumerate(m):o+=bytes([t|(0x80 if i==len(m)-1 else 0)])+len(d).to_bytes(3,'big')+d
    return o+b''.join(fr),raw,sr,nc,bps,(bl,var,tot,'md5' if any(md) else '')
cs=[flac() for _ in range(N)];rs=run([rec(20,c[0]) for c in cs]);st=collections.Counter()
for c,r in zip(cs,rs):
    if r[0]:
        try:
            q,_=sf.read(io.BytesIO(c[0]),dtype='int32',always_2d=True);ref='ref-ok'
        except Exception as x:ref='ref '+repr(x)[-50:]
        st['rej',ref]+=1
        if st['s']<8:st['s']+=1;print('REJ',r[1],ref,c[2:])
    elif r[1]!=struct.pack('<III',*c[2:5])+c[1]:st['DIFF']+=1;print('DIFF',c[2:])
    else:st['ok']+=1
print('flac crafted decode',N,dict(st))
# soundfile -> blood, blood -> soundfile
st=collections.Counter();G=np.random.default_rng(int(sys.argv[1]))
A=[]
for i in range(N//2):
    nc=R.choice([1,2,2,3,5,8]);bps=R.choice([8,16,16,24]);n=R.choice([1,2,15,16,17,100,4095,4096,4097,R.randint(1,20000)])
    k=R.randrange(6);hi=(1<<bps-1)-1;t=np.arange(n)[:,None]
    if k==0:a=G.integers(-hi-1,hi+1,(n,nc))
    elif k==1:a=(hi*.9*np.sin(t*G.uniform(.001,1,(1,nc)))).astype(np.int64)
    elif k==2:a=np.repeat(G.integers(-hi-1,hi+1,(1,nc)),n,0)
    elif k==3:a=np.where(G.random((n,nc))<.5,-hi-1,hi)
    elif k==4:a=np.clip(np.cumsum(G.integers(-9,10,(n,nc)),0),-hi-1,hi)
    else:a=(G.integers(-hi-1,hi+1,(n,nc))>>4)<<4
    if nc>1 and R.random()<.4:a[:,1]=np.clip(a[:,0]+G.integers(-3,4,n),-hi-1,hi)
    A.append((nc,bps,n,k,a,R.choice([8000,44100,48000,192000,12345])))
def ple(a,bps):
    b=a.reshape(-1).astype('<i4').tobytes();x=np.frombuffer(b,np.uint8).reshape(-1,4)[:,:bps//8];return x.tobytes()
rc=[]
for nc,bps,n,k,a,sr in A:
    b=io.BytesIO();sf.write(b,(a<<(32-bps)).astype(np.int32),sr,format='FLAC',subtype={8:'PCM_S8',16:'PCM_16',24:'PCM_24'}[bps],compression_level=R.random());rc.append(rec(20,b.getvalue()))
for x,r in zip(A,run(rc)):
    st['sf2blood '+('ok' if r[0]==0 and r[1][12:]==ple(x[4],x[1]) else 'BAD')]+=1
    if r[0]:print(r[1],x[:4])
rs=run([rec(21,ple(a,bps),sr,nc|bps<<8) for nc,bps,n,k,a,sr in A])
for x,r in zip(A,rs):
    if r[0]:st['enc rej']+=1;continue
    q,sr=sf.read(io.BytesIO(r[1]),dtype='int32',always_2d=True)
    st['blood2sf '+('ok' if sr==x[5] and np.array_equal(q>>(32-x[1]),x[4]) else 'BAD')]+=1
print(dict(st))
