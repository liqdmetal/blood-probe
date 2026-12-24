import sys,random,io,collections,struct
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2]); G=np.random.default_rng(int(sys.argv[1]))
def gen():
    w=R.choice([1,2,3,7,8,9,15,16,17,33,64,R.randrange(1,200)]);h=R.choice([1,2,3,8,9,16,17,R.randrange(1,120)])
    y,x=np.mgrid[0:h,0:w];k=R.randrange(6)
    if k==0:a=G.integers(0,256,(h,w,4))
    elif k==1:a=np.stack([x*R.randint(1,9)+y*R.randint(1,9) for _ in range(4)],-1)&255
    elif k==2:a=127+127*np.stack([np.sin(x/R.uniform(2,30)+y/R.uniform(2,30)) for _ in range(4)],-1)
    elif k==3:pal=G.integers(0,256,(R.choice([1,2,3,4,16,17,200]),4));a=pal[G.integers(0,len(pal),(h,w))]
    elif k==4:a=np.where(((x//5+y//3)&1)[...,None],G.integers(0,256,4),G.integers(0,256,4))
    else:a=np.cumsum(G.integers(-3,4,(h,w,4)),1)&255
    a=a.astype(np.uint8);al=R.random()<.6
    im=Image.fromarray(a if al else a[...,:3])
    o=dict(lossless=R.random()<.45,quality=R.choice([0,1,10,40,75,90,100]),method=R.randrange(7),exact=R.random()<.5)
    if al:o['alpha_quality']=R.choice([0,20,50,100])
    b=io.BytesIO()
    if R.random()<.1:
        ims=[im.copy() for _ in range(2)];im.save(b,'WEBP',save_all=True,append_images=ims,**o);o['anim']=1
    else: im.save(b,'WEBP',**o)
    return b.getvalue(),(w,h,k,al,o)
cs=[gen() for _ in range(N)]
rs=run([rec(1,c[0]) for c in cs]);st=collections.Counter();pi=run([rec(14,c[0]) for c in cs])
for c,r,i in zip(cs,rs,pi):
    e=np.array(Image.open(io.BytesIO(c[0])).convert('RGBA'))
    if r[0]: st['rej']+=1;print('REJ',c[1],r[1][:80]);continue
    w,h,p=img(r[1]);g=np.frombuffer(p,np.uint8).reshape(h,w,4)
    if g.shape!=e.shape: st['shape']+=1;continue
    d=int(np.abs(g.astype(int)-e).max()); st[('ll ' if c[1][4]['lossless'] else 'lossy ')+str(d)]+=1
    if d and st['s']<6: st['s']+=1;print(d,c[1],int((g!=e).any(-1).sum()))
print('webp',N,dict(st))
