import sys,random,io,collections,struct
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
def lzw(px,mcs,clearevery=None,noclear=False):
    clear=1<<mcs;eoi=clear+1;bits=[];out=bytearray();acc=n=0
    def put(c,w):
        nonlocal acc,n
        acc|=c<<n;n+=w
        while n>=8: out.append(acc&255);acc>>=8;n-=8
    d={(i,):i for i in range(clear)};nx=eoi+1;w=mcs+1
    if not noclear: put(clear,w)
    cur=();cnt=0
    first=True
    for p in px:
        t=cur+(p,)
        if t in d: cur=t;continue
        put(d[cur],w);cnt+=1
        if nx<4096: 
            d[t]=nx;nx+=1
            if nx-1==(1<<w) and w<12: w+=1
        elif not DEFER[0] :
            put(clear,w);d={(i,):i for i in range(clear)};nx=eoi+1;w=mcs+1
        cur=(p,)
        if clearevery and cnt%clearevery==0:
            put(d[cur],w)
            # decoder adds entry for this code
            if nx<4096:
                nx+=1
                if nx-1==(1<<w) and w<12: w+=1
            put(clear,w);d={(i,):i for i in range(clear)};nx=eoi+1;w=mcs+1;cur=()
    if cur: 
        put(d[cur],w)
        if nx<4096:
            nx+=1
            if nx-1==(1<<w) and w<12: w+=1
    put(eoi,w)
    if n: out.append(acc&255)
    return bytes(out)
DEFER=[False]
def sub(b,sz):
    o=b''
    for i in range(0,len(b),sz): o+=bytes([len(b[i:i+sz])])+b[i:i+sz]
    return o+b'\0'
def gen():
    W=R.randint(1,60);H=R.randint(1,40)
    gb=R.randint(1,8) if R.random()<.85 else 0
    gp=[tuple(R.randrange(256) for _ in range(3)) for _ in range(1<<gb)] if gb else None
    bg=R.randrange(1<<gb) if gb else 0
    b=b'GIF89a'+struct.pack('<HHBBB',W,H,(0x80|(gb-1)) if gb else 0,bg,0)
    if gb:b+=bytes(x for p in gp for x in p)
    if R.random()<.5:b+=b'\x21\xff\x0bNETSCAPE2.0\x03\x01'+struct.pack('<H',R.randrange(5))+b'\0'
    frames=[];nf=R.randint(1,5)
    for fi in range(nf):
        if fi==0 and R.random()<.5: x=y=0;w=W;h=H
        elif fi==0 or R.random()<.8:
            x=R.randrange(W);y=R.randrange(H);w=R.randint(1,W-x);h=R.randint(1,H-y)
        else: x=R.randrange(W+3);y=R.randrange(H+3);w=R.randint(1,W+4);h=R.randint(1,H+4)
        lb=R.randint(1,8) if not gb or R.random()<.3 else 0
        pal=[tuple(R.randrange(256) for _ in range(3)) for _ in range(1<<lb)] if lb else gp
        disp=R.randrange(4);tr=R.randrange(len(pal)) if R.random()<.6 else None
        gce=R.random()<.85; delay=R.randrange(300)
        if gce:b+=b'\x21\xf9\x04'+struct.pack('<BHB',disp<<2|(tr is not None),delay,tr or 0)+b'\0'
        else: disp=0;tr=None;delay=0
        if R.random()<.2:b+=b'\x21\xfe'+sub(b'hello',3)
        il=R.random()<.4
        few=R.random()<.5
        px=[R.randrange(min(len(pal),3) if few else len(pal)) for _ in range(w*h)]
        if R.random()<.3 and w*h>1: 
            v=px[0];px=[v if R.random()<.95 else q for q in px]
        b+=b'\x2c'+struct.pack('<HHHHB',x,y,w,h,(0x80|(lb-1) if lb else 0)|(0x40 if il else 0))
        if lb:b+=bytes(v for p in pal for v in p)
        need=max(2,(max(px)).bit_length()); mcs=R.randint(need,8)
        order=list(range(h))
        if il: order=[*range(0,h,8),*range(4,h,8),*range(2,h,4),*range(1,h,2)]
        s=[q for r in order for q in px[r*w:r*w+w]]
        DEFER[0]=R.random()<.5
        b+=bytes([mcs])+sub(lzw(s,mcs,R.choice([None,None,5,300])),R.choice([1,7,255]))
        frames.append((x,y,w,h,px,pal,disp,tr,delay))
    b+=b';'
    return b,W,H,frames,gp,bg
def compose(W,H,frames):
    cv=np.zeros((H,W,4),np.uint8);out=[]
    for x,y,w,h,px,pal,disp,tr,delay in frames:
        prev=cv.copy()
        for j in range(h):
            for i in range(w):
                q=px[j*w+i]
                if q==tr or y+j>=H or x+i>=W: continue
                cv[y+j,x+i]=(*pal[q],255)
        out.append((delay*10,cv.copy()))
        if disp==2: cv=cv.copy();cv[y:y+h,x:x+w]=0
        elif disp==3: cv=prev
    return out
if __name__=='__main__':
    from PIL import Image,ImageSequence
    cs=[gen() for _ in range(N)]
    rs=run([rec(2,c[0]) for c in cs]);r1=run([rec(1,c[0]) for c in cs]);st=collections.Counter()
    for c,r,q in zip(cs,rs,r1):
        W,H=c[1],c[2];de=None;e=[]
        try:
            im=Image.open(io.BytesIO(c[0]))
            for k in range(im.n_frames): im.seek(k);im.load();e.append((im.info.get('duration',0),np.array(im.convert('RGBA'))))
        except Exception as x: de=repr(x)
        if r[0] or de:
            st[(r[1].decode()[:40] if r[0] else 'ok',de)]+=1
            if st['s']<6:st['s']+=1;print('REJ',r[1][:20],de,W,H,[(f[:4],f[6],f[7]) for f in c[3]])
            continue
        o=r[1];sz=12+W*H*4;n=(len(o)-4)//sz
        if n!=len(e): st['nframes']+=1;print('N',n,len(e));continue
        for k,(d,p) in enumerate(e):
            dl,w,h=struct.unpack_from('<III',o,k*sz);g=np.frombuffer(o[k*sz+12:k*sz+sz],np.uint8).reshape(H,W,4)
            if dl!=c[3][k][8]*10: st['delay']+=1
            if p.shape!=g.shape: st['pilshape']+=1;break
            vis=(g==p).all()
            if not vis:
                va=(g[...,3]==p[...,3]).all() and (g[p[...,3]>0]==p[p[...,3]>0]).all()
                kk='hidden' if va else 'pix'
                st[kk]+=1
                if st[kk]<5:print(kk,'frame',k,W,H,'bg',c[5],'gp',bool(c[4]),[(f[:4],f[6],f[7]) for f in c[3]],'n',int((g!=p).any(-1).sum()),g[(g!=p).any(-1)][:3].tolist(),p[(g!=p).any(-1)][:3].tolist())
                break
            if k==0 and (q[0] or q[1][8:]!=g.tobytes()): st['decode!=frame0']+=1
        else: st['same']+=1
    print('gif',N,dict(st))
