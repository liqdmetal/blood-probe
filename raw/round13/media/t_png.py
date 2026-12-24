import sys,random,zlib,struct,io
sys.path.insert(0,'/home/a3090/blood-r13/lanes/media')
from mkit import *
import numpy as np
from PIL import Image
import PIL; print('pillow',PIL.__version__)
R=random.Random(int(sys.argv[1])); N=int(sys.argv[2])
CH={0:1,2:3,3:1,4:2,6:4}
def filt(rows,bpp,mode):
    out=bytearray();prev=bytes(len(rows[0]))
    for r in rows:
        f=R.randrange(5) if mode==5 else mode
        o=bytearray(len(r))
        for i,x in enumerate(r):
            a=r[i-bpp] if i>=bpp else 0; b=prev[i]; c=prev[i-bpp] if i>=bpp else 0
            if f==0:p=0
            elif f==1:p=a
            elif f==2:p=b
            elif f==3:p=(a+b)>>1
            else:
                q=a+b-c;pa,pb,pc=abs(q-a),abs(q-b),abs(q-c)
                p=a if pa<=pb and pa<=pc else b if pb<=pc else c
            o[i]=(x-p)&255
        out.append(f);out+=o;prev=r
    return out
def pack(samples,bd):
    if bd==16: return b''.join(struct.pack('>H',s) for s in samples)
    if bd==8: return bytes(samples)
    o=bytearray();acc=n=0
    for s in samples:
        acc=(acc<<bd)|s;n+=bd
        if n==8:o.append(acc);acc=n=0
    if n:o.append((acc<<(8-n))&255)
    return bytes(o)
def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
A7=[(0,0,8,8),(4,0,8,8),(0,4,4,8),(2,0,4,4),(0,2,2,4),(1,0,2,2),(0,1,1,2)]
def gen():
    ct=R.choice([0,2,3,4,6]); bd=R.choice({0:[1,2,4,8,16],2:[8,16],3:[1,2,4,8],4:[8,16],6:[8,16]}[ct])
    w=R.choice([1,2,3,5,7,8,9,15,16,17,31,33,64,65,R.randrange(1,130)]);h=R.choice([1,2,3,5,8,9,17,R.randrange(1,40)])
    c=CH[ct]; m=(1<<bd)-1
    small=R.random()<.4
    vals=[R.randint(0,m) for _ in range(4)]
    pal=None;trns=None
    if ct==3:
        n=R.choice([1<<bd,R.randint(1,1<<bd)]); pal=[tuple(R.randrange(256) for _ in range(3)) for _ in range(n)]
        if R.random()<.6: trns=[R.choice([0,255,R.randrange(256)]) for _ in range(R.randint(1,n))]
        S=lambda:R.randrange(n)
    else: S=(lambda:R.choice(vals)) if small else (lambda:R.randint(0,m))
    px=[[[S() for _ in range(c)] for _ in range(w)] for _ in range(h)]
    if ct in(0,2) and R.random()<.6: trns=list(px[R.randrange(h)][R.randrange(w)])
    il=R.random()<.45
    bpp=max(1,bd*c//8); raw=bytearray(); mode=R.randrange(6)
    passes=A7 if il else [(0,0,1,1)]
    for x0,y0,dx,dy in passes:
        rows=[pack([s for p in px[y][x0::dx] for s in p],bd) for y in range(y0,h,dy)]
        if rows and rows[0]: raw+=filt(rows,bpp,mode)
    z=zlib.compress(bytes(raw),R.choice([0,1,6,9]))
    b=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,bd,ct,0,0,il))
    if R.random()<.2:b+=chunk(b'gAMA',struct.pack('>I',45455))
    if R.random()<.2:b+=chunk(b'tEXt',b'a\0b')
    if pal:b+=chunk(b'PLTE',bytes(x for p in pal for x in p))
    if trns: b+=chunk(b'tRNS',bytes(trns) if ct==3 else b''.join(struct.pack('>H',t) for t in trns))
    k=R.choice([1,1,3]); step=max(1,-(-len(z)//k))
    for i in range(0,len(z),step): b+=chunk(b'IDAT',z[i:i+step])
    if R.random()<.1:b+=chunk(b'IDAT',b'')
    b+=chunk(b'IEND',b'')
    s8=(lambda v:v>>8) if bd==16 else (lambda v:v*255//m)
    o=bytearray()
    for row in px:
        for p in row:
            if ct==3: o+=bytes(pal[p[0]])+bytes([trns[p[0]] if trns and p[0]<len(trns) else 255])
            else:
                q=[s8(v) for v in p]
                a=q[-1] if ct in(4,6) else (0 if trns and p==trns else 255)
                o+=bytes([q[0]]*3 if ct in(0,4) else q[:3])+bytes([a])
    return b,w,h,bytes(o),(ct,bd,w,h,il,bool(trns))
cs=[gen() for _ in range(N)]
rs=run([rec(1,c[0]) for c in cs]); bad=0
r2=run([rec(16,c[0]) for c in cs])
pi=run([rec(14,c[0]) for c in cs]); badp=0;badi=0
import collections; fails=collections.Counter()
for c,r,q,i in zip(cs,rs,r2,pi):
    if r[0] or img(r[1])!=(c[1],c[2],c[3]):
        bad+=1; fails[c[4][:2]]+=1
        if bad<8: print('BAD',c[4],r[0],r[1][:60] if r[0] else '')
    im=Image.open(io.BytesIO(c[0]))
    e=im.convert('RGBA').tobytes()
    if q[0] or img(q[1])[2]!=e:
        badp+=1
        if badp<5: print('PILBAD',c[4],im.mode,q[0],q[1][:20])
    w,h,ch,al,f=struct.unpack('<IIBBB',i[1])
    if (w,h,ch,f)!=(c[1],c[2],CH[c[4][0]],1): badi+=1
print('png decode',N,'bad',bad,'pillowmode bad',badp,'inspect bad',badi,fails)
