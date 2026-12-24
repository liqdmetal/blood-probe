import sys,random,io,collections
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
import imagecodecs
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); G=np.random.default_rng(int(sys.argv[1]))
def gen():
    w=R.choice([1,2,3,7,8,9,15,16,17,33,64,100,R.randrange(1,300)]);h=R.choice([1,2,3,8,9,16,17,R.randrange(1,80)])
    k=R.randrange(7)
    if k==0:a=G.integers(0,256,(h,w,4),dtype=np.uint8)
    elif k==1:
        pal=G.integers(0,256,(R.choice([1,2,3,4,5,16,17,255,256]),4),dtype=np.uint8); a=pal[G.integers(0,len(pal),(h,w))]
    elif k==2:
        y,x=np.mgrid[0:h,0:w]; a=np.stack([x*3,y*5,x+y,255-0*x],-1).astype(np.uint8)
    elif k==3:
        a=np.zeros((h,w,4),np.uint8);a[...]=G.integers(0,256,4)
    elif k==4:
        t=G.integers(0,256,(4,5,4),dtype=np.uint8); a=np.tile(t,(h//4+1,w//5+1,1))[:h,:w]
    elif k==5:
        a=np.cumsum(G.integers(-2,3,(h,w,4)),1).astype(np.uint8)
    else:
        a=np.repeat(G.integers(0,256,(h,w//9+1,4),dtype=np.uint8),9,1)[:,:w]
    a=a.copy(); al=R.randrange(4)
    if al==0:a[...,3]=255
    if al==1:a[...,3]=np.where(a[...,3]&1,255,0)
    return a
cs=[gen() for _ in range(N)]
for op,name in((3,'png'),(7,'webp'),(8,'bmp'),(9,'qoi'),(10,'ppm'),(6,'gif')):
    rs=run([rec(op,mk(a.shape[1],a.shape[0],a.tobytes())) for a in cs]);bad=0;rej=0
    back=run([rec(1,r[1]) for r in rs])
    for a,r,k in zip(cs,rs,back):
        if r[0]:
            if op==6:
                c=np.unique(np.where(a[...,3:]==0,0*a,a).reshape(-1,4),axis=0); 
                c2=np.unique(a.reshape(-1,4),axis=0); trs=c2[c2[:,3]==0]
                ok=len(c2)<=256 and set(c2[:,3])<= {0,255} and len(trs)<=1
                rej+=1
                if not ok: continue
            bad+=1; print(name,'ERR',a.shape,r[1][:80]); continue
        try:
            if op==9: e=imagecodecs.qoi_decode(r[1]); 
            elif op==7: e=imagecodecs.webp_decode(r[1],hasalpha=True)
            else: e=np.array(Image.open(io.BytesIO(r[1])).convert('RGBA'))
        except Exception as x: bad+=1; print(name,'REF',a.shape,repr(x)[:100]); continue
        if e.shape[-1]==3: e=np.dstack([e,np.full(e.shape[:2],255,np.uint8)])
        w=a.copy()
        if op==10: w[...,3]=255
        if op==6: 
            m=w[...,3]>0; okk=(e[...,3]==w[...,3]).all() and (e[m]==w[m]).all()
        else: okk=np.array_equal(e,w)
        ok2=k[0]==0 and k[1][8:]==w.tobytes()
        if not okk or not ok2:
            bad+=1
            if bad<5: print(name,'DIFF',a.shape,okk,ok2)
    print(name,'encode',N,'bad',bad,'rej',rej)
