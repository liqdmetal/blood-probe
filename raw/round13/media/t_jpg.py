import sys,random,io,collections,struct
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); G=np.random.default_rng(int(sys.argv[1]))
# --- mini encoder with arbitrary sampling / scan structure / random coefs
ZZ=[0,1,8,16,9,2,3,10,17,24,32,25,18,11,4,5,12,19,26,33,40,48,41,34,27,20,13,6,7,14,21,28,35,42,49,56,57,50,43,36,29,22,15,23,30,37,44,51,58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63]
class BW:
    def __init__(s): s.o=bytearray();s.a=0;s.n=0
    def put(s,v,n):
        if n==0:return
        s.a=(s.a<<n)|v;s.n+=n
        while s.n>=8:
            b=(s.a>>(s.n-8))&255;s.o.append(b)
            if b==255:s.o.append(0)
            s.n-=8
        s.a&=(1<<s.n)-1
    def flush(s):
        if s.n: s.put((1<<(8-s.n))-1,8-s.n)
def cat(v): return abs(v).bit_length()
def vb(v,n): return v if v>0 else v+(1<<n)-1
# flat 8-bit code tables: DC 12 syms length 4; AC all 162+ symbols length 8/9
DCs=list(range(12)); DCb=[0,0,0,12]+[0]*12
ACs=[(r<<4)|s for r in range(16) for s in range(1,11)]+[0,0xF0]
ACb=[0]*7+[200-0-60]+[0,0]*0+[22]+[0]*7
def codes(bits,syms):
    d={};c=0;k=0
    for l in range(1,17):
        for _ in range(bits[l-1]): d[syms[k]]=(c,l);c+=1;k+=1
        c<<=1
    return d
DC=codes(DCb,DCs);AC=codes(ACb,ACs)
assert len(AC)==162
def seg(m,d): return bytes([255,m])+struct.pack('>H',len(d)+2)+d
def mini(progdc=False):
    nc=R.choice([1,3,3,3,4]); 
    while 1:
        sf=[(R.randint(1,4),R.randint(1,4)) if R.random()<.35 else (R.randint(1,2),R.randint(1,2)) for _ in range(nc)]
        hm=max(a for a,b in sf);vm=max(b for a,b in sf)
        if sum(a*b for a,b in sf)<=10 and all(hm%a==0 and vm%b==0 for a,b in sf): break
    w=R.randint(1,70);h=R.randint(1,50)
    qt=[R.choice([1,2,8,16,R.randint(1,40)]) for _ in range(64)]
    mx=-(-w//(8*hm));my=-(-h//(8*vm))
    co=[]
    for a,b in sf:
        W=mx*a;H=my*b
        g={}
        for y in range(H):
            for x in range(W):
                bl=[0]*64; bl[0]=R.randint(-60,60)*8//qt[0]
                for _ in range(R.randint(0,6)): 
                    k=R.randint(1,63 if R.random()<.5 else 8);bl[k]=int(R.randint(-120,120)//qt[k])
                g[x,y]=bl
        co.append(g)
    ids=[1,2,3,4][:nc]
    out=b'\xff\xd8'
    if nc==3 or nc==1: out+=seg(0xE0,b'JFIF\0\1\1\0\0\1\0\1\0\0')
    if nc==4: out+=seg(0xEE,b'Adobe\0\x64\0\0\0\0'+bytes([R.choice([0,2])]))
    out+=seg(0xDB,b'\0'+bytes(qt))
    sof=R.choice([0xC0,0xC1])
    out+=seg(sof,struct.pack('>BHHB',8,h,w,nc)+b''.join(bytes([i,a<<4|b,0]) for i,(a,b) in zip(ids,sf)))
    out+=seg(0xC4,b'\0'+bytes(DCb)+bytes(DCs))+seg(0xC4,b'\x10'+bytes(ACb)+bytes(ACs))
    inter=R.random()<.6
    scans=[list(range(nc))] if inter else [[c] for c in range(nc)]
    if not inter and nc>=3 and R.random()<.4: scans=[[0],list(range(1,nc))]
    for sc in scans:
        ri=R.choice([0,0,1,2,5]); out+=seg(0xDD,struct.pack('>H',ri))
        out+=seg(0xDA,bytes([len(sc)])+b''.join(bytes([ids[c],0]) for c in sc)+b'\0\x3f\0')
        bw=BW();pred=[0]*nc;cnt=0;rst=0
        def enc(c,bl):
            d=bl[0]-pred[c];pred[c]=bl[0];n=cat(d);bw.put(*DC[n]);bw.put(vb(d,n) if n else 0,n)
            run=0;last=max([k for k in range(1,64) if bl[k]],default=0)
            for k in range(1,last+1):
                v=bl[k]
                if not v: run+=1;continue
                while run>15: bw.put(*AC[0xF0]);run-=16
                n=cat(v);bw.put(*AC[run<<4|n]);bw.put(vb(v,n),n);run=0
            if last<63: bw.put(*AC[0])
        if len(sc)==1:
            c=sc[0];a,b=sf[c]
            W=-(-(-(-w*a//hm))//8);H=-(-(-(-h*b//vm))//8)
            units=[[(c,x,y)] for y in range(H) for x in range(W)]
        else:
            units=[[(c,X*sf[c][0]+x,Y*sf[c][1]+y) for c in sc for y in range(sf[c][1]) for x in range(sf[c][0])] for Y in range(my) for X in range(mx)]
        for i,u in enumerate(units):
            if ri and i and i%ri==0:
                bw.flush();bw.o+=bytes([255,0xD0+rst]);rst=(rst+1)&7;pred=[0]*nc
            for c,x,y in u: enc(c,co[c][x,y])
        bw.flush();out+=bytes(bw.o)
    return out+b'\xff\xd9',('mini',nc,tuple(sf),w,h,scans)
def pilg():
    w=R.choice([1,2,7,8,9,15,16,17,31,33,R.randrange(1,200)]);h=R.choice([1,2,7,8,9,15,16,17,R.randrange(1,100)])
    mode=R.choice(['L','RGB','RGB','RGB','CMYK','RGBk'])
    n={'L':1,'CMYK':4}.get(mode,3)
    k=R.randrange(4)
    y,x=np.mgrid[0:h,0:w]
    if k==0:a=G.integers(0,256,(h,w,n))
    elif k==1:a=np.stack([(x*R.randint(1,9)+y*R.randint(1,9)) for _ in range(n)],-1)&255
    elif k==2:a=127+127*np.stack([np.sin(x/R.uniform(2,30)+y/R.uniform(2,30)) for _ in range(n)],-1)
    else:a=np.where(((x//5+y//3)&1)[...,None],G.integers(0,256,n),G.integers(0,256,n))
    a=a.astype(np.uint8)
    im=Image.fromarray(a[...,0] if n==1 else a,{'RGBk':'RGB'}.get(mode,mode))
    o=dict(quality=R.choice([1,10,50,75,90,95,100]),progressive=R.random()<.5,optimize=R.random()<.5)
    if n==3 and mode=='RGB':o['subsampling']=R.choice([0,1,2])
    if mode=='RGBk':o['keep_rgb']=True
    if R.random()<.4:o['restart_marker_blocks']=R.choice([1,2,3,7,64])
    elif R.random()<.2:o['restart_marker_rows']=1
    b=io.BytesIO();im.save(b,'JPEG',**o);return b.getvalue(),(mode,w,h,o)
def cmp(cs,label,scale=8):
    rs=run([rec(1,c[0]) for c in cs]) if scale==8 else run([rec(12,c[0],scale) for c in cs])
    st=collections.Counter();shown=0
    for c,r in zip(cs,rs):
        try:
            im=Image.open(io.BytesIO(c[0]))
            if scale<8:
                sz=im.size;k=8//scale;im._size=(-(-sz[0]//k),-(-sz[1]//k));t=im.tile[0];im.tile=[t._replace(extents=(0,0)+im._size)];im.decoderconfig=(k,0)
            if im.mode=='CMYK' and 0: pass
            e=np.array(im.convert('RGB')).astype(int);ee=None
        except Exception as x: ee=repr(x)
        if r[0]==255: st['CRASH']+=1;print('CRASH',c[1],r[1][:200],c[0].hex()[:2000]);continue
        if ee or r[0]:
            st[('ref-rej' if ee else 'ref-ok')+(' blood-rej' if r[0] else ' blood-ok')]+=1
            if bool(ee)!=bool(r[0]) and shown<6: shown+=1;print(label,c[1],ee,r[1][:50])
            continue
        w,h,p=img(r[1]); 
        if (h,w)!=e.shape[:2]: st['size']+=1; print('SIZE',c[1],w,h,e.shape);continue
        d=np.abs(np.frombuffer(p,np.uint8).reshape(h,w,4)[...,:3].astype(int)-e).max()
        st['d=%d'%d if d<3 else 'd>=3']+=1
        if d>=1 and shown<8: shown+=1;print(label,'delta',d,c[1])
    print(label,scale,len(cs),dict(st))
if __name__=='__main__':
    a=[pilg() for _ in range(N)]
    cmp(a,'pil');
    for s in (4,2,1): cmp(a,'pil',s)
    m=[mini() for _ in range(N//2)]
    cmp(m,'mini')
    for s in (4,2,1): cmp(m,'mini',s)
